# 클라우드 인스턴스 및 AI API 실행 기록

- 리전: ap-northeast-2 (서울)
- 작업 날짜: <YYYY-MM-DD>

> `< >` 칸은 전부 **내 환경에서 실행한 출력 원문**으로 바꿉니다. `< >`가 하나라도 남으면 FAIL입니다.

## ① 루트 → IAM 사용자 전환 (평가 #1, #9)
| 구분 | 콘솔 오른쪽 위 계정 표시 (화면 글자 그대로) |
|---|---|
| 전환 전 (루트) | `<예: 내이름 / 계정 ID 1234-5678-9012>` |
| 전환 후 (IAM) | `<예: mission-user @ 1234-5678-9012>` |

```text
$ aws sts get-caller-identity
<출력 원문 — "Arn": "arn:aws:iam::...:user/..." 가 보여야 함. ":root" 면 루트로 접속한 것>
```
- 계정 번호: `<12자리>` / 사용자 ARN: `<arn:aws:iam::...:user/...>`

**전환 이유 (본인 말로 다듬기):** 루트 계정은 결제 정보 변경이나 계정 삭제까지 모든 권한을 가지고 있고, 권한을 줄일 수 없습니다. 실습용 IAM 사용자에게는 EC2·CloudShell·CloudTrail 조회 권한만 주었기 때문에, 이 계정이 털리거나 내가 실수해도 피해가 그 범위 안에 머뭅니다.

## ② 인스턴스 · 키페어
| 항목 | 값 |
|---|---|
| 인스턴스 ID | `<i-...>` |
| 인스턴스 생성 시각 | `<LaunchTime>` |
| 유형 / OS | t3.micro / Ubuntu 24.04 LTS |
| 키페어 이름 / ID | `mission-key` / `<key-...>` |
| 키페어 생성 시각 | `<CreateTime>` |

```text
<describe-instances / describe-key-pairs 출력 원문>
```

### 키 파일 보관 위치와 분실 영향 (평가 #14)
- 보관 위치: `<예: /Users/내이름/.ssh/mission-key.pem>` (`ls -l` 로 확인한 실제 경로. 저장소 폴더 밖)
- 분실하면: AWS는 공개 키만 갖고 있고 프라이빗 키(.pem)는 생성할 때 한 번만 내려줍니다. 잃어버리면 **다시 받을 수 없고**, 이 인스턴스에 SSH로 들어갈 방법이 사라집니다. 복구하려면 인스턴스를 새로 만들거나 디스크를 다른 인스턴스에 붙여 키를 바꾸는 번거로운 작업이 필요합니다.
- 유출되면: 누구나 내 서버에 접속할 수 있으므로 키페어를 지우고 새로 만들어야 합니다.

## ③ 접속 전 확인
```text
$ ls -l ~/.ssh/mission-key.pem
<-r-------- ... 출력 원문>
$ aws ec2 describe-security-groups --group-ids <sg-...> --query 'SecurityGroups[].IpPermissions[?FromPort==`22`].IpRanges[].CidrIp' --output text
<내IP/32>
```

## ④ SSH 접속 후 명령 실행 (평가 #1)
```text
$ ssh -i ~/.ssh/mission-key.pem ubuntu@<공인 IP>
<접속 직후 나오는 Welcome to Ubuntu ... 화면 첫 몇 줄>
ubuntu@ip-...:~$ whoami; hostname; uname -r
<출력>
ubuntu@ip-...:~$ curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id; echo
<i-... — ②의 인스턴스 ID와 같아야 함>
```

## ⑤ 웹 서버 (평가 #2, #8, #13)
**선택과 이유:** Ubuntu는 `apt` 패키지 관리자를 쓰므로 `apt install nginx` 한 줄로 설치됩니다. Nginx는 설치하면 서비스가 등록되고, Ubuntu 패키지는 기본 페이지 위치가 `/var/www/html` 입니다. 그래서 명령이 `apt`(설치) → `systemctl`(실행·자동시작) → `/var/www/html/index.html`(페이지) 순서로 이어집니다. (Amazon Linux였다면 `dnf`, `/usr/share/nginx/html`)

```text
$ sudo apt update && sudo apt install -y nginx
<마지막 몇 줄>
$ sudo systemctl enable --now nginx
$ systemctl is-active nginx
active
$ echo '<h1>mission-server OK</h1>' | sudo tee /var/www/html/index.html
$ curl -sI http://localhost | head -n 1
<HTTP/1.1 200 OK — 상태줄 원문>
$ curl -s http://localhost
<h1>mission-server OK</h1>
```

**200으로 확인된 것 / 확인 안 된 것**
| 확인됨 | 확인 안 됨 |
|---|---|
| 인스턴스 **안에서** Nginx가 80번 포트로 요청을 받음 | 인터넷(내 PC 브라우저)에서 접속되는지 — 보안 그룹에 80번을 열지 않았음 |
| 내가 만든 페이지가 응답됨 (본문 확인) | HTTPS(443), 도메인 연결 |
| 서비스가 active 상태 | 많은 요청을 받을 때의 성능 |

## ⑥ AI API 호출 (평가 #3, #11)
- 서비스: Google Gemini API (결제 수단 없이 키 발급)
- 키 설정: `read -rs GEMINI_API_KEY` → `export GEMINI_API_KEY`

**키가 설정됐는지 마스킹해서 확인:**
```text
$ echo "길이: ${#GEMINI_API_KEY}, 앞 4자리: ${GEMINI_API_KEY:0:4}****"
<길이: 39, 앞 4자리: AIza****>
```

**호출 1회:**
```text
$ python3 ai_call.py "클라우드 컴퓨팅을 한 문장으로 설명해줘"
<POST ... / request body: ... / HTTP 200 / 응답 본문 원문 전체>
```
응답에서 읽은 것: 모델 `<modelVersion 값>`, 사용량 `<usageMetadata 의 totalTokenCount>`

**키가 남을 수 있는 경로와 이번 조치 (본인 말로 다듬기)**
| 경로 | 남는 경우 | 이번 조치 |
|---|---|---|
| 코드 파일 (`ai_call.py`) | `KEY = "AIza..."` 처럼 직접 적을 때 | 코드는 `os.environ` 에서만 읽음. 코드에 키 없음 |
| 셸 기록 `~/.bash_history` | `export GEMINI_API_KEY=AIza...` 를 직접 칠 때 | `read -rs` 로 입력해 기록에 안 남김 |
| 설정 파일 `~/.bashrc`, `.env` | 매번 입력이 귀찮아 저장할 때 | 저장 안 함 (로그아웃하면 사라짐) |
| 실행 기록·제출 문서 | `env`, `echo $KEY` 출력을 그대로 붙일 때 | 마스킹 출력만 붙임 |
| GitHub 커밋 기록 | 한 번이라도 커밋하면 지워도 기록에 남음 | 커밋 전 `git grep "AIza"` 확인 |

키가 노출됐다면: AI Studio에서 그 키를 삭제하고 새로 발급합니다.

**흔적 확인과 제거:**
```text
$ grep -rlI "AIza" ~ 2>/dev/null; echo "검색 끝"
<검색 끝 — 파일 이름이 하나도 없어야 함>
$ grep -c "AIza" ~/.bash_history
<0>
$ unset GEMINI_API_KEY; env | grep -c GEMINI
<0>
```

## ⑦ 보너스: 껐다 켠 뒤 비교
```text
<stop / start / describe-instances 출력 원문>
```

| 항목 | 끄기 전 | 켠 뒤 | 남음/사라짐 |
|---|---|---|---|
| 인스턴스 ID | | | |
| 프라이빗 IP | | | |
| 공인 IPv4 | | | |
| EBS 볼륨 ID | | | |
| 디스크 파일 `~/marker.txt` | | | |
| Nginx 설치·페이지 (200) | | | |
| Nginx 자동 실행 | | | |
| 환경변수 `GEMINI_API_KEY` | | | |
| 메모리·프로세스 (`uptime`) | | | |

**오래 켜 둘 때 먼저 확인할 것 (본인 말로):**
1. 공인 IP가 바뀌므로 접속 주소를 고정해야 하는지 (탄력적 IP는 따로 요금이 붙음)
2. 재시작 후 웹 서버가 저절로 켜지는지 (`systemctl enable`)
3. 켜 둔 시간만큼 붙는 비용: 인스턴스, 공인 IPv4, EBS
