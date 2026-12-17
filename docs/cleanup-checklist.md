# 클라우드 자원 점검 및 정리 체크리스트

## 자원 목록
| 자원 | 식별자 | 생성 시각 | 과금 시작 시점 | 정리 후 조회 결과 |
|---|---|---|---|---|
| EC2 인스턴스 | `i-...` | `<LaunchTime>` | running 상태가 되면 | terminated |
| 키페어 | `mission-key` (`key-...`) | `<CreateTime>` | 해당 없음 (무료) | InvalidKeyPair.NotFound |
| EBS 볼륨 | `vol-...` | `<CreateTime>` | 볼륨이 생성되면 (인스턴스를 꺼도 계속) | InvalidVolume.NotFound |
| 보안 그룹 | `sg-...` | 해당 없음 | 해당 없음 (무료) | InvalidGroup.NotFound |
| 공인 IPv4 주소 | `<다시 켠 뒤의 IP>` | 해당 없음 | 인스턴스에 주소가 붙어 있는 동안 | 인스턴스 종료로 반납됨, describe-addresses 빈 결과 |

> 과금 설명은 아래 링크로 직접 확인한 뒤 본인 말로 고쳐 쓰세요.

## 과금 기준 정리 (본인 말로)
- EC2 인스턴스: <켜져 있는 시간만큼. 꺼 두면 인스턴스 요금은 멈춤. t3 Unlimited 모드 CPU 초과분 주의>
- EBS 볼륨: <용량(GB) × 시간. 인스턴스를 꺼도 남아 있으면 계속 과금>
- 공인 IPv4: <시간당 $0.005. 인스턴스를 끄면 자동 할당 주소는 반납>
- 키페어 · 보안 그룹: <요금 없음. 다만 남겨 두면 보안 관리 대상>
- 내 계정 플랜: <무료 플랜 / 유료 플랜, 크레딧 잔액, 예산 알림 설정 여부>

## 정리 명령과 결과
```text
$ aws ec2 terminate-instances --instance-ids i-...
<출력>
$ aws ec2 delete-key-pair --key-name mission-key
<출력>
$ aws ec2 delete-security-group --group-id sg-...
<출력>
$ rm ~/.ssh/mission-key.pem
```

## 정리 후 재조회
```text
$ aws ec2 describe-instances --instance-ids i-... --query 'Reservations[].Instances[].State.Name' --output text
terminated
$ aws ec2 describe-key-pairs --key-names mission-key
<An error occurred (InvalidKeyPair.NotFound) ...>
$ aws ec2 describe-volumes --volume-ids vol-...
<An error occurred (InvalidVolume.NotFound) ...>
$ aws ec2 describe-security-groups --group-ids sg-...
<An error occurred (InvalidGroup.NotFound) ...>
$ aws ec2 describe-addresses --output text
<빈 출력>
$ ls ~/.ssh/mission-key.pem
<No such file or directory>
```

## CloudTrail 이벤트
| 이벤트 | 시각 | 사용자 | 인스턴스 ID |
|---|---|---|---|
| RunInstances | | | `i-...` |
| TerminateInstances | | | `i-...` |

```text
$ aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=i-... ...
<출력>
```
