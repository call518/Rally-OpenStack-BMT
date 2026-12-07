# ToDo

Task의 미해결 항목입니다. 영어판: [ToDo.md](ToDo.md).

## Octavia.create_and_update_loadbalancers가 리소스를 남김

2026-12-06 실행(task `f2a710a5`, workload `eb5782b8`) 후 발견: load balancer
`s_rally_eb5782b8_*`(amphora 포함)와 context가 만든 network, subnet
`c_rally_eb5782b8_*`가 남았습니다. Task와 SLA는 그대로 통과했습니다.

원인 (rally-openstack 4.1.0):

1. Scenario가 load balancer 이름을 바꾸고(`load_balancer_set`) 기다리지 않고
   끝납니다. Octavia는 몇 초 동안 `PENDING_UPDATE` 상태를 유지합니다.
2. Cleanup이 곧바로 삭제를 요청해 409를 받습니다. 대기 없이 3회 재시도하고
   409 `PENDING_DELETE`만 무시하므로 경고만 남기고 포기합니다.
3. Load balancer의 VIP 포트가 network를 사용 중이라 network context도 network와
   subnet을 지우지 못합니다.

대안 (미결정):

- Workload를 비활성화하고 task 헤더의 "Not covered"에 기록.
- 갱신 후 대기하고 load balancer를 삭제하는 custom scenario로 대체 (유지보수할
  plugin 코드가 늘어남).

그 전까지는 남은 리소스를 `./bin/rally-task cleanup --delete`로 지웁니다(README의
Cleanup 참고).
