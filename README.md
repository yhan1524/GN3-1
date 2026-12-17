# AWS EC2 실습 진행 가이드 (초보자용)

> 이 순서대로 따라 하면서, 각 단계의 **출력 원문을 복사해 docs/ 문서의 빈칸에 붙여 넣으면** 끝입니다.
> `< >` 로 표시된 부분은 본인 값으로 바꾸세요. 리전은 항상 **서울(ap-northeast-2)**.

## 0. 준비 (루트 계정으로 1회)
1. 루트 계정에 **MFA** 설정: 오른쪽 위 계정 이름 → 보안 자격 증명 → MFA 할당
2. **요금 플랜 확인**: 결제 및 비용 관리 콘솔 홈에서 무료/유료 플랜 확인. 유료 플랜이면 Budgets에서 예산 알림(예: $5) 설정
3. **AI API 키 발급**: Google AI Studio(aistudio.google.com) → API 키 생성. 발급 화면의 데이터 사용 정책(무료 티어 입력이 개선에 쓰일 수 있는지)을 읽어 둡니다.

## 1. IAM 사용자 만들기 (루트 계정으로)
1. IAM → 사용자 → 사용자 생성 → "콘솔 액세스 제공" 체크
2. 권한: 정책 직접 연결 → `AmazonEC2FullAccess`, `AWSCloudShellFullAccess`, `AWSCloudTrail_ReadOnlyAccess`
3. 화면에 나온 **콘솔 로그인 URL**로 로그아웃 후 IAM 사용자로 다시 로그인 → 리전 **서울** 선택
4. 위쪽 `>_` 아이콘으로 **CloudShell** 열고 실행 → run-log.md ①에 기록

```bash
aws sts get-caller-identity
```

## 2. 인스턴스 만들기 (EC2 → 인스턴스 시작)
| 항목 | 선택 |
|---|---|
| 이름 | `mission-server` |
| AMI | Ubuntu Server 24.04 LTS |
| 유형 | t3.micro |
| 키 페어 | 새 키 페어 생성 → 이름 `mission-key`, RSA, `.pem` → 다운로드 |
| 네트워크 | 보안 그룹 생성, **SSH 허용 → 소스: 내 IP** |
| 스토리지 | 8 GiB gp3 |

> 다운로드한 `mission-key.pem` 은 다시 받을 수 없습니다. `~/.ssh/` 로 옮겨 보관하세요. **저장소 폴더 안에 두지 마세요.**

시작 후 CloudShell에서 식별자·생성 시각을 조회합니다. (run-log.md ②, 체크리스트 표에 사용)

```bash
aws ec2 describe-instances --filters Name=tag:Name,Values=mission-server \
  --query 'Reservations[].Instances[].[InstanceId,LaunchTime,PublicIpAddress,KeyName,SecurityGroups[0].GroupId]' --output table
aws ec2 describe-key-pairs --key-names mission-key --query 'KeyPairs[].[KeyName,KeyPairId,CreateTime]' --output table
aws ec2 describe-volumes --filters Name=attachment.instance-id,Values=<i-...> \
  --query 'Volumes[].[VolumeId,Size,CreateTime,State]' --output table
aws ec2 describe-security-groups --group-ids <sg-...> \
  --query 'SecurityGroups[].IpPermissions[?FromPort==`22`].IpRanges[].CidrIp' --output text
```
마지막 명령의 결과가 `<내 IP>/32` 하나면 정상입니다. (내 IP 확인: 내 PC에서 `curl https://checkip.amazonaws.com`)

## 3. SSH 접속 (내 PC 터미널)
```bash
chmod 400 ~/.ssh/mission-key.pem          # 나만 읽을 수 있게
ls -l ~/.ssh/mission-key.pem              # -r-------- 이면 OK
ssh -i ~/.ssh/mission-key.pem ubuntu@<공인 IP>
```
> Windows PowerShell은 `chmod` 대신:
> `icacls $HOME\.ssh\mission-key.pem /inheritance:r /grant:r "$($env:USERNAME):R"` 후 `icacls $HOME\.ssh\mission-key.pem` 로 확인

접속 후 서버 안에서 확인:
```bash
whoami; hostname; uname -r
TOKEN=$(curl -s -X PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 60")
curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id; echo
```
마지막 줄에 나온 `i-...` 가 콘솔의 인스턴스 ID와 같으면 성공입니다.

## 4. 웹 서버 (서버 안에서)
```bash
sudo apt update && sudo apt install -y nginx
sudo systemctl enable --now nginx
echo '<h1>mission-server OK</h1>' | sudo tee /var/www/html/index.html
curl -sI http://localhost | head -n 1        # HTTP/1.1 200 OK 가 나오면 성공
```

## 5. AI API 호출 (서버 안에서)
`scripts/ai_call.py` 를 서버로 복사합니다 (내 PC에서):
```bash
scp -i ~/.ssh/mission-key.pem scripts/ai_call.py ubuntu@<공인 IP>:~
```
서버 안에서:
```bash
python3 --version                    # 3.10 이상인지 확인 (Ubuntu 24.04는 3.12)
read -rs GEMINI_API_KEY              # 키를 붙여넣고 Enter (화면에 안 보임, 기록에도 안 남음)
export GEMINI_API_KEY
echo "길이: ${#GEMINI_API_KEY}, 앞 4자리: ${GEMINI_API_KEY:0:4}****"   # 마스킹 확인 (이 출력을 기록)
python3 ai_call.py --list            # 사용 가능한 모델 이름 확인
python3 ai_call.py "클라우드 컴퓨팅을 한 문장으로 설명해줘"
```
`HTTP 200` 과 응답 본문을 run-log.md ⑤에 붙입니다. 실패 코드가 나오면 troubleshooting.md 에 기록하세요.

**왜 `read -rs` 인가?** `export KEY=값` 으로 직접 치면 값이 `~/.bash_history` 에 남습니다. `read -s` 는 입력이 화면·셸 기록에 남지 않고, 현재 셸 세션의 메모리(환경변수)에만 있다가 로그아웃하면 사라집니다.

**키 흔적 확인·제거** (Gemini 키는 `AIza` 로 시작):
```bash
grep -rlI "AIza" ~ 2>/dev/null; echo "검색 끝"   # 파일 이름만 출력. 아무것도 없어야 정상
unset GEMINI_API_KEY; env | grep -c GEMINI      # 0 이면 제거됨
```
내 PC 저장소에서도 커밋 전에 `git grep -n "AIza"` 로 확인합니다.

## 6. 보너스: 껐다 켜기 (정리 전에!)
1. 서버 안에서 표시용 파일을 만듭니다: `echo before-stop > ~/marker.txt`
2. CloudShell:
```bash
aws ec2 stop-instances --instance-ids <i-...>
aws ec2 wait instance-stopped --instance-ids <i-...>
aws ec2 start-instances --instance-ids <i-...>
aws ec2 wait instance-running --instance-ids <i-...>
aws ec2 describe-instances --instance-ids <i-...> \
  --query 'Reservations[].Instances[].[InstanceId,PrivateIpAddress,PublicIpAddress,State.Name]' --output table
```
3. **바뀐 공인 IP**로 다시 SSH 접속 후:
```bash
cat ~/marker.txt                      # 파일이 남았나
systemctl is-active nginx             # enable 했으니 자동 실행됐나
curl -sI http://localhost | head -n 1
echo "${GEMINI_API_KEY:-비어 있음}"    # 환경변수는 사라졌나
uptime                                # 재부팅됐나 (메모리 초기화)
```
4. 결과를 run-log.md 보너스 표에 채우고, 체크리스트의 **공인 IPv4 행만** 새 IP로 고칩니다.

## 7. 정리 (CloudShell)
```bash
aws ec2 terminate-instances --instance-ids <i-...>
aws ec2 wait instance-terminated --instance-ids <i-...>
aws ec2 delete-key-pair --key-name mission-key
aws ec2 delete-security-group --group-id <sg-...>
```
내 PC: `rm ~/.ssh/mission-key.pem` (Windows: `Remove-Item $HOME\.ssh\mission-key.pem`)

**다시 조회해서 확인** → cleanup-checklist.md 에 출력 붙이기:
```bash
aws ec2 describe-instances --instance-ids <i-...> --query 'Reservations[].Instances[].State.Name' --output text   # terminated
aws ec2 describe-key-pairs --key-names mission-key          # InvalidKeyPair.NotFound 오류 = 삭제됨
aws ec2 describe-volumes --volume-ids <vol-...>             # InvalidVolume.NotFound = 삭제됨
aws ec2 describe-security-groups --group-ids <sg-...>       # InvalidGroup.NotFound = 삭제됨
aws ec2 describe-addresses --output text                    # 빈 결과 = 남은 고정 IP 없음
```
누락 검토용 리전 전체 조회는 cleanup-checklist.md 3절의 명령을 그대로 실행하세요.

## 8. CloudTrail 이벤트 (종료 후 5~15분 기다린 뒤)
```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=<i-...> \
  --query 'Events[?EventName==`RunInstances`||EventName==`TerminateInstances`].[EventTime,EventName,Username]' --output table
```
안 보이면 몇 분 뒤 다시 실행하세요.

## 9. 제출 전 체크
- [ ] `.pem`, 키 값, 비밀번호가 저장소에 없음 (`git grep -n "AIza"`, `git status` 확인)
- [ ] 식별자가 run-log.md 와 체크리스트에서 같음 (공인 IPv4만 예외)
- [ ] 모든 출력은 스크린샷이 아닌 텍스트 코드 블록
- [ ] "왜 이렇게 했는지"는 본인 말로 작성
