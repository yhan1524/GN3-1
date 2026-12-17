# 클라우드 인스턴스 및 AI API 실행 기록

- 리전: ap-northeast-2 (서울)
- 작업 날짜: <YYYY-MM-DD>

## ① IAM 사용자 접속 확인 (CloudShell)
```text
$ aws sts get-caller-identity
<출력 붙여넣기 — Account, Arn 이 보여야 함>
```
- 계정 번호: `<12자리>`
- 사용자 ARN: `arn:aws:iam::<계정번호>:user/<이름>`

## ② 인스턴스 · 키페어
| 항목 | 값 |
|---|---|
| 인스턴스 ID | `i-...` |
| 인스턴스 생성 시각 | `<LaunchTime>` |
| 유형 / OS | t3.micro / Ubuntu 24.04 LTS |
| 키페어 이름 | `mission-key` |
| 키페어 생성 시각 | `<CreateTime>` |
| 키 파일 보관 위치 | `~/.ssh/mission-key.pem` (내 PC, 저장소 밖) |

```text
<describe-instances / describe-key-pairs 출력 붙여넣기>
```

## ③ 접속 전 확인
키 파일 권한:
```text
$ ls -l ~/.ssh/mission-key.pem
<출력>
```
보안 그룹 SSH 22/tcp 허용 출처:
```text
$ aws ec2 describe-security-groups --group-ids <sg-...> --query ...
<출력 — 내 IP/32 하나>
```

## ④ SSH 접속 후 명령 실행
```text
$ ssh -i ~/.ssh/mission-key.pem ubuntu@<공인 IP>
$ whoami; hostname; uname -r
<출력>
$ curl ... /meta-data/instance-id
<출력 — 위 인스턴스 ID와 같아야 함>
```

## ⑤ 웹 서버
```text
$ sudo apt install -y nginx
$ sudo systemctl enable --now nginx
$ echo '<h1>mission-server OK</h1>' | sudo tee /var/www/html/index.html
$ curl -sI http://localhost | head -n 1
<HTTP/1.1 200 OK>
```

## ⑥ AI API 호출
- 서비스: Google Gemini API (결제 수단 없이 키 발급 가능)
- 키 설정 방법: `read -rs GEMINI_API_KEY && export GEMINI_API_KEY`
- 이 방법을 고른 이유(본인 말로): <예: export 로 직접 입력하면 셸 기록에 남기 때문에…>
- 키가 저장될 수 있는 곳: <셸 기록, ~/.bashrc, .env 파일, 프로세스 환경변수 등 — 본인 말로 설명>

```text
$ python3 ai_call.py "클라우드 컴퓨팅을 한 문장으로 설명해줘"
<POST ... / request body / HTTP 200 / 응답 본문 원문 — 키 값 없음>
```
응답에서 읽은 것: 모델 이름 `<modelVersion>`, 사용량 `<usageMetadata 의 토큰 수>`

키 흔적 제거 확인:
```text
$ grep -rlI "AIza" ~ 2>/dev/null; echo "검색 끝"
<출력>
$ unset GEMINI_API_KEY; env | grep -c GEMINI
0
```

## ⑦ 보너스: 껐다 켠 뒤 비교
```text
<stop / start / describe-instances 출력 붙여넣기>
```

| 항목 | 끄기 전 | 켠 뒤 | 결과 |
|---|---|---|---|
| 인스턴스 ID | `i-...` | `i-...` | 남음 / 바뀜 |
| 프라이빗 IP | | | |
| 공인 IPv4 | | | |
| EBS 볼륨 ID | | | |
| 디스크 파일 (`~/marker.txt`) | 있음 | | |
| 설치한 Nginx와 페이지 | 200 OK | | |
| Nginx 자동 실행 | active | | |
| 환경변수 `GEMINI_API_KEY` | 설정됨 | | |
| 메모리·실행 중 프로세스 (`uptime`) | | | |

**서버를 오래 켜 둘 때 먼저 확인할 것** (본인 말로):
1. <예: 공인 IP가 바뀌면 접속 주소가 달라지므로 고정 IP가 필요한지>
2. <예: 재시작 후에도 웹 서버가 자동으로 켜지는지>
3. <예: 켜 둔 시간만큼 붙는 비용(인스턴스·공인 IP·EBS)>
