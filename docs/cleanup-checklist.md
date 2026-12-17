# 클라우드 자원 점검 및 정리 체크리스트

> `< >` 칸은 전부 실제 조회 출력으로 바꿉니다.

## 1. 자원 목록 (평가 #4)
| 자원 | 식별자 | 생성 시각 | 과금 시작 시점 | 정리 후 조회 결과 |
|---|---|---|---|---|
| EC2 인스턴스 | `<i-...>` | `<LaunchTime>` | 상태가 running이 된 순간부터 초 단위 (최소 60초) | `<terminated>` |
| 키페어 | `<mission-key / key-...>` | `<CreateTime>` | 과금 없음 | `<InvalidKeyPair.NotFound>` |
| EBS 볼륨 | `<vol-...>` | `<CreateTime>` | 볼륨이 생성된 순간부터 (인스턴스를 꺼도 계속) | `<InvalidVolume.NotFound>` |
| 보안 그룹 | `<sg-...>` | 해당 없음 (조회 결과에 생성 시각 없음) | 과금 없음 | `<InvalidGroup.NotFound>` |
| 공인 IPv4 주소 | `<다시 켠 뒤의 IP>` | 해당 없음 | 주소가 인스턴스에 붙은 순간부터 (시간당 $0.005) | `<describe-addresses 빈 결과>` |
| 네트워크 인터페이스 (ENI) | `<eni-...>` | 해당 없음 | 과금 없음 | `<빈 결과>` |

## 2. 무엇을 직접 만들었고 무엇이 딸려 생겼나 (평가 #7)
| 자원 | 만든 조작 | 직접/파생 | 정리 방법 |
|---|---|---|---|
| 키페어 | 인스턴스 시작 화면 "새 키 페어 생성" | 직접 | 따로 삭제 (`delete-key-pair`) + 내 PC의 .pem 삭제 |
| 보안 그룹 | 인스턴스 시작 화면 "보안 그룹 생성" | 직접 | 따로 삭제 (`delete-security-group`) |
| EC2 인스턴스 | "인스턴스 시작" 버튼 | 직접 | `terminate-instances` |
| EBS 볼륨 | 인스턴스 시작 시 AMI 설정에 따라 루트 디스크가 자동 생성 | 파생 | 종료 시 함께 삭제(종료 시 삭제 = 예). **꼭 다시 조회해 확인** |
| 공인 IPv4 | 서브넷의 "퍼블릭 IP 자동 할당" 설정 때문에 자동 부여 | 파생 | 인스턴스를 끄거나 종료하면 반납 |
| ENI | 인스턴스 시작 시 자동 생성 | 파생 | 종료 시 함께 삭제 |

**구분하는 이유:** 직접 만든 것은 내가 따로 지워야 남지 않고, 파생된 것은 대부분 함께 사라지지만 설정에 따라 남을 수 있습니다(예: 종료 시 삭제를 끈 EBS). 그래서 둘 다 정리 후 다시 조회합니다.

## 3. 추적 기준과 누락 검토 (평가 #6)
- **추적 기준:** 서울 리전에서 이번 실습 시간 동안 생긴 자원 전부. 인스턴스에 `Name=mission-server` 태그를 달아 찾습니다.
- **누락 검토:** 이름으로만 찾으면 이름 없는 자원을 놓치므로, 정리 후 **리전 전체를 종류별로** 조회합니다.

```text
$ aws ec2 describe-instances --query 'Reservations[].Instances[].[InstanceId,State.Name]' --output text
<출력 — 내 인스턴스만 terminated 로 보이거나 빈 결과>
$ aws ec2 describe-volumes --query 'Volumes[].VolumeId' --output text
<빈 결과>
$ aws ec2 describe-key-pairs --query 'KeyPairs[].KeyName' --output text
<빈 결과>
$ aws ec2 describe-security-groups --query 'SecurityGroups[?GroupName!=`default`].GroupId' --output text
<빈 결과 — 기본(default) 보안 그룹은 처음부터 있던 것이라 제외>
$ aws ec2 describe-network-interfaces --query 'NetworkInterfaces[].NetworkInterfaceId' --output text
<빈 결과>
$ aws ec2 describe-addresses --output text
<빈 결과>
```
누락 검토 결과: `<남은 자원 없음 / 남은 자원과 조치>`

## 4. 비용이 시작되는 순간 비교 (평가 #10)
| 자원 | 비용이 시작되는 순간 | 멈추는 순간 | 차이가 나는 이유 |
|---|---|---|---|
| EC2 인스턴스 | running 이 될 때 | stopped/terminated 가 될 때 | CPU·메모리를 쓰는 동안만 빌리는 것 |
| EBS 볼륨 | 볼륨이 만들어질 때 | 볼륨을 삭제할 때 | 데이터를 보관하는 공간을 계속 차지 → **꺼 둬도 과금** |
| 공인 IPv4 | 주소가 붙을 때 | 주소가 반납될 때 | 부족한 IPv4 주소를 점유하는 값 |
| 키페어·보안 그룹·ENI | 과금 없음 | — | 설정 정보일 뿐 |

추가 확인: t3.micro는 기본 Unlimited 모드라 CPU를 많이 쓰면 추가 요금이 붙을 수 있습니다.
내 계정 플랜: `<무료 / 유료>`, 크레딧 잔액 `<$...>`, 예산 알림 `<설정함 / 해당 없음>`

## 5. 정리 명령과 결과
```text
$ aws ec2 terminate-instances --instance-ids <i-...>
<출력 원문>
$ aws ec2 wait instance-terminated --instance-ids <i-...>
$ aws ec2 delete-key-pair --key-name mission-key
<출력 원문>
$ aws ec2 delete-security-group --group-id <sg-...>
<출력 원문>
$ rm ~/.ssh/mission-key.pem && ls ~/.ssh/mission-key.pem
<No such file or directory>
```

## 6. CloudTrail 이벤트
| 이벤트 | 시각 | 사용자 | 인스턴스 ID |
|---|---|---|---|
| RunInstances | `<>` | `<mission-user>` | `<i-...>` |
| TerminateInstances | `<>` | `<mission-user>` | `<i-...>` |

```text
$ aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=<i-...> --query 'Events[?EventName==`RunInstances`||EventName==`TerminateInstances`].[EventTime,EventName,Username]' --output table
<출력 원문>
```
