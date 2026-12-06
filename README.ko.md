# Rally-OpenStack-BMT

클라우드의 모든 OpenStack 서비스를 대상으로 기능 및 성능 테스트를 수행하는 단일
[Rally](https://rally.readthedocs.io/) task입니다. Kolla-Ansible 클라우드
(environment `OpenStack-Kolla-Single`)를 대상으로 개발 및 실행합니다.

## 파일

| 경로 | 용도 |
|---|---|
| `kolla-single-full.yaml.jinja` | Task (Rally task format v2, Jinja2 template) |
| `templates/heat/` | Heat workload가 사용하는 Heat template |
| `plugins/` | 읽기 전용 API 부하용 custom Rally scenario (`ReadOnlyAPI.*`) |
| `scripts/rally-task` | 선택 사항인 편의용 wrapper ([rally-task](#rally-task-선택-사항) 참고) |
| `scripts/rally-cleanup` | Rally 실행이 남긴 리소스를 찾아 삭제 ([Cleanup](#cleanup) 참고) |
| `ToDo.md`, `ToDo.ko.md` | Task의 미해결 항목 |
| `env.yaml.template` | Rally environment spec 샘플 |
| `rally.conf.template` | Rally 설정 샘플 (database 위치) |
| `img/` | 이 README에 쓰인 report 스크린샷 |

`env.yaml`(인증 정보), `rally.sqlite`, `index.html`은 git에서
제외됩니다. `env*.yaml` 형식의 추가 environment spec(예: `env.prod.yaml`)도
제외됩니다.

## 요구 사항

- `.venv`에 Python 3.11 이상과 `rally-openstack` 설치 (`rally`는 의존성으로 함께
  설치됨). rally-openstack 4.1.0, rally 5.2.0으로 검증했으며, 다른 버전에서는
  scenario 이름이나 동작이 다를 수 있음
- Rally 호스트에서 클라우드 API로 접근 가능해야 함. autoscaling workload가
  호출하는 Heat CFN API(`heat-api-cfn`, 포트 8000) 포함
- 클라우드 admin 인증 정보
- 브라우저로 HTML report를 볼 웹 서버 (선택)

## 설정

```bash
# 1. 가상 환경
uv venv --seed --python 3.12 .venv
uv pip install --python .venv rally-openstack pre-commit
source .venv/bin/activate

# 2. Rally database 위치
#    설정 파일이 없으면 Rally는 /tmp/rally.sqlite($TMPDIR이 설정되어 있으면 그
#    경로)를 사용하며, 재부팅이나 임시 파일 정리 시 삭제될 수 있습니다.
mkdir -p ~/.rally
cp rally.conf.template ~/.rally/rally.conf
#    "connection"을 사용할 rally.sqlite 파일의 절대 경로로 수정.
#    슬래시 4개 필수: sqlite:////절대/경로/rally.sqlite
#    (3개면 현재 디렉터리 기준 상대 경로가 됨)
rally db create            # 새 빈 database일 때만

# 3. Environment
cp env.yaml.template env.yaml
#    auth_url, 비밀번호, users 입력
rally env create --name OpenStack-Kolla-Single --spec env.yaml
rally env check
```

## 사용법

venv를 활성화한 상태로 저장소 루트에서 실행합니다. Heat template과 plugin
경로는 현재 디렉터리 기준 상대 경로입니다.

```bash
rally --plugin-paths plugins task validate kolla-single-full.yaml.jinja
rally --plugin-paths plugins task start kolla-single-full.yaml.jinja
rally task report --out kolla-single-full.html    # 마지막 task의 report
scripts/rally-cleanup                             # 남은 리소스 확인
```

`scripts/rally-cleanup`은 실행 후 남은 리소스를 보여줍니다. `--delete`로 지우기
전에 [Cleanup](#cleanup)을 참고하십시오.

`--plugin-paths plugins`는 `plugins/`의 custom scenario를 불러옵니다(환경 변수
`RALLY_PLUGIN_PATHS=plugins`도 같음). 이 옵션이 없으면 검증이 "There is no
Scenario plugin `ReadOnlyAPI.keystone`" 오류로 실패합니다. Plugin 없이 실행하려면
`--task-args '{"enable_api_read": false}'`를 전달합니다.

`rally task start`는 성공 시 0, SLA 실패 시 2를 반환합니다.
`rally task report`는 UUID를 생략하면 마지막으로 시작한 task를 사용합니다. 다른
task는 `rally task report <task-uuid> --out <file>`로 지정합니다(UUID는
`rally task list`로 확인).

### rally-task (선택 사항)

`scripts/rally-task`는 Rally에 포함되지 않은 로컬 편의용 wrapper입니다. 인자를
`rally task`에 그대로 전달하고, `start`/`restart` 후 HTML report를 web root(기본값
`/var/www/html`, `RALLY_TASK_WEB_ROOT`로 변경 가능)에
`<확장자를 제외한 task 파일명>.html`로 기록하며 `index.html`을 그 파일로 링크합니다.
이 저장소의 `plugins/`를 `RALLY_PLUGIN_PATHS`에 추가하므로 `--plugin-paths`가
필요 없습니다. 명령 없이 task 파일만 주면 거부합니다. 필요할 때만 사용하면 되며, 자세한 내용은
`rally-task --help`로 확인합니다.

```bash
sudo ln -s "$PWD/scripts/rally-task" /usr/local/bin/rally-task
rally-task start kolla-single-full.yaml.jinja    # → /var/www/html/kolla-single-full.html
```

### Task 인자

`--task-args '{"name": value, ...}'`로 전달합니다.

| 인자 | 기본값 | 의미 |
|---|---|---|
| `image_name` | `cirros-0.6.3-x86_64` | 서버 이미지 |
| `flavor_name` | `m1.tiny` | 서버 flavor |
| `image_username` | `cirros` | 이미지의 SSH 사용자 |
| `floating_network` | `public-external-net` | 외부 네트워크 |

부하 관련 인자는 [부하](#부하)를 참고하십시오.

스위치 (`true`는 실행, `false`는 건너뜀):

| 스위치 | 기본값 |
|---|---|
| `enable_keystone`, `enable_token_validation`, `enable_nova`, `enable_cinder`, `enable_neutron`, `enable_glance`, `enable_heat`, `enable_octavia`, `enable_barbican`, `enable_gnocchi`, `enable_vm_data_plane`, `enable_quotas`, `enable_api_read` | `true` |
| `enable_nova_aggregate_hosts` | `false` |

`enable_nova_aggregate_hosts`는 실제 compute 호스트를 테스트용 aggregate
(availability zone `nova`)에 일시적으로 추가합니다. 실행 중인 서버에는 영향이
없지만, cleanup이 실패하면 호스트가 해당 aggregate에 남습니다. `enable_nova`도
`true`일 때만 실행됩니다.

`enable_api_read`는 읽기 전용 API 부하를 실행합니다(plugin 필요). 각 workload는
해당 서비스의 스위치도 따릅니다(Placement는 `enable_nova`를 따름).

```bash
rally --plugin-paths plugins task start kolla-single-full.yaml.jinja --task-args '{"enable_heat": false, "enable_octavia": false}'
```

## 부하

기본값은 소규모 테스트 클라우드에 맞춘 가벼운 부하입니다. 전체 약 2,000회 반복,
동시 API 요청 최대 10개, 같은 종류의 리소스는 동시에 최대 4개까지 존재합니다.
`times`는 workload의 반복 횟수, `concurrency`는 동시에 실행되는 반복 수입니다.

| 구분 | 인자 (기본값) | Workload | Workload별 부하 |
|---|---|---|---|
| 기능 `[F]` | `func_times` (2) | 85개 (그 외 30개는 1회 고정) | `func_times`회, 1개씩 |
| API 처리량 `[P]` | `api_times` (100), `api_concurrency` (10) | Keystone token 발급 및 검증, Nova·Glance 목록 조회, Barbican secret·Gnocchi metric 생성/삭제 (6개); Keystone, Nova, Placement, Cinder, Neutron, Glance, Heat, Octavia, Barbican, Gnocchi 읽기 전용 API 부하 (10개) | 100회, 동시 10개 |
| 리소스 생애주기 `[P]` | `perf_times` (20), `perf_concurrency` (4) | 서버 부팅, volume 생성(빈 volume, 이미지 기반), network, port, floating IP, 이미지 업로드, Heat stack (8개) | 20회, 동시 4개 |
| | `router_concurrency` (2) | Router 생성/삭제 | `perf_times`회, 동시 2개 |
| | `bfv_times` (15) | Boot from volume | 15회, 동시 `perf_concurrency`개 |
| | `multi_boot_times` (5), `multi_boot_count` (4) | 한 번의 부팅 요청으로 여러 서버 생성 | 서버 4대 요청 5회, 1개씩 |
| Load balancer `[P]` | `lb_times` (2) | Octavia load balancer 생성/삭제 | 2회, 1개씩 |
| 게스트 I/O `[P]` | `func_times` (2) | 게스트 내부 `dd` 쓰기/읽기 | 2회, 1개씩 |

### 대규모 클라우드에 맞추기

- Concurrency는 최대 부하를, `times`는 표본 크기를 정합니다. 백분위 값이 의미
  있도록 `times`를 concurrency의 5~10배 이상으로 유지하십시오.
- `api_concurrency`: API worker와 controller 수에 맞춰 늘립니다.
- `perf_concurrency`, `router_concurrency`, `multi_boot_count`: 실행 중인 반복마다
  서버, volume, network, router를 점유합니다. Compute 용량(`flavor_name` 단위)과
  environment project의 quota가 concurrency와 기존 리소스를 합한 양을 감당해야
  합니다.
- `bfv_times`: volume이 workload 종료 시에만 삭제되므로 `bfv_times`와 기존
  volume 수의 합이 volume quota 안에 들어야 합니다.
- 이 값들을 올리기 전에 project quota부터 올리십시오.

Quota를 올린 다중 노드 클라우드 예시:

```bash
rally --plugin-paths plugins task start kolla-single-full.yaml.jinja --task-args '{
  "api_times": 500, "api_concurrency": 50,
  "perf_times": 100, "perf_concurrency": 20, "router_concurrency": 10,
  "bfv_times": 50, "multi_boot_count": 10}'
```

## 결과 해석

HTML report는 `rally task report`로 만듭니다([사용법](#사용법) 참고).

- **SLA**: 모든 workload는 `failure_rate: max 0`을 사용합니다. 통과는 모든 반복이
  성공했다는 뜻이며 속도와는 무관합니다. SLA 실패 시 `rally task start`는 종료
  코드 2를 반환합니다.
- **속도**: workload마다 "Load duration", "Full duration", "Total durations" 표
  (Min, Median, 90%ile, 95%ile, Max, Avg, Success, Count)가 전체 반복과 atomic
  action(API 호출 또는 대기 단위)별로 표시됩니다.
- 소요 시간 기준은 클라우드마다 다르므로 설정하지 않았습니다. 같은 task 인자로 한
  번 실행한 결과를 baseline으로 삼아 UUID를 보관하고, 이후 실행과 비교하십시오.

```bash
rally task list                                          # task UUID 확인
rally task report <baseline-uuid> <new-uuid> --out compare.html
rally task trends <uuid> <uuid> ... --out trends.html
```

Baseline이 생기면 workload의 `sla`에 소요 시간 기준(`max_avg_duration`,
`max_seconds_per_iteration`)을 추가할 수 있습니다.

### Report 예시

이 task를 기본 인자로 실행한 결과입니다.

**Task overview**: workload마다 소요 시간, 반복 횟수, 오류 수, SLA 결과(✔ 또는 ✖)가
한 줄로 표시됩니다. 왼쪽 메뉴에서 workload를 선택하면 상세 화면이 열립니다.

![Task overview](img/report-task-overview.png)

**Workload의 Overview 탭**: `perf_times` 20, `perf_concurrency` 4인 `[P]` workload
`NovaServers.boot_and_delete_server`입니다.

- Load duration 49.7초는 20회 반복에 걸린 시간이고, Full duration 63.0초는
  context 준비와 정리(여기서는 임시 network) 시간까지 포함합니다.
- SLA `failure_rate` 통과: 20회 중 실패 0회.
- Total durations: 서버 부팅은 중앙값 6.7초, 95%ile 8.9초, 서버 삭제는 중앙값
  2.4초가 걸렸습니다.
- Load Profile: 실행 시간 대부분 동안 4개 반복이 동시에 실행되어
  `perf_concurrency`와 일치합니다.

![Workload overview](img/report-workload-overview.png)

**Workload의 Details 탭**: 반복마다 atomic action별 소요 시간과 전체 대비 비율
(`nova.boot_server` 75%, `nova.delete_server` 25%)이 표시됩니다. 어떤 API 호출이
느린지 찾을 때 사용합니다.

![Workload details](img/report-workload-details.png)

실패한 workload에는 **Failures** 탭이 추가되어, 실패한 반복마다 오류 유형과
메시지가 표시됩니다.

## 테스트 범위

기본 144개 workload: Keystone, Nova, Cinder, Neutron, Glance, Heat, Octavia,
Barbican, Gnocchi, quota, VM data plane(부팅, floating IP, SSH, metadata, dd 부하).
`[F]` workload는 기능 동작을 확인하고, `[P]` workload는 소요 시간을 측정합니다.
모든 workload의 SLA는 `failure_rate: max 0`입니다.

읽기 전용 API 부하(`plugins/readonly_api.py`의 `ReadOnlyAPI.*`)는 rally-openstack에
없는 부분을 채웁니다. 서비스마다 한 번의 반복에서 해당 서비스의 목록/조회 API를
admin으로 호출합니다(예: Neutron network, port, router, agent; Placement resource
provider, resource class, trait). 리소스를 만들지 않습니다. 각 호출은 report의
Details 탭에 atomic action으로 표시됩니다.

제외 항목:

- Live/cold migration, resize: compute 호스트가 2대 이상 필요하며, 현재 테스트
  클라우드는 1대.
- 현재 테스트 클라우드에 배포되지 않은 서비스: Designate, Ceilometer, Neutron
  BGPVPN, trunk extension, Neutron LBaaS.
- Aodh alarm: rally-openstack 4.1.0에 Rally scenario가 없음.
- rally-openstack 4.1.0에서 리소스를 남기는 scenario:
  `Octavia.*_pools`, `BarbicanOrders.create_key_and_delete`,
  `BarbicanContainers.create_and_add`.
- `NeutronNetworks.set_and_clear_router_gateway`: 외부 네트워크를 생성함.

자세한 내용은 task 파일 헤더에 있습니다.

## Cleanup

Rally는 자신이 만든 리소스(이름이 `s_rally_` 또는 `c_rally_`로 시작)를 삭제합니다.
Cleanup 실패는 경고 로그로만 남고 task를 실패시키지 않으므로, 실행 후마다 남은
리소스를 확인하십시오. `rally env cleanup`은 도움이 되지 않습니다.
rally-openstack 4.1.0에서 OpenStack 리소스를 하나도 지우지 않습니다.

`scripts/rally-cleanup`(venv 활성화 상태)은 배포된 모든 서비스에 대해
rally-openstack 자체의 cleanup을 실행합니다. `--delete`를 주지 않으면 목록만
출력합니다. 다음 두 조건을 모두 만족하는 리소스를 고릅니다.

- 이름이 Rally 형식(`s_rally_<8>_<8>`, `c_rally_<8>_<8>`)임.
- 앞쪽 8자(리소스를 만든 workload UUID에서 옴)가 Rally database에 기록된
  실행과 일치함. 리소스마다 해당 task와 workload를 함께 출력합니다.

`--any-run`은 database 대조를 건너뛰어, database에 기록이 없는 실행(다른
database나 유실된 database, 삭제한 task)의 잔여 리소스도 고릅니다. 사람이 Rally
형식으로 이름 지은 리소스도 고르므로 `--delete`를 붙이기 전에 목록을
확인하십시오. Rally cleanup이라면 지웠을 이름 없는 리소스(예: Keystone EC2
credential)는 항상 건너뜁니다.

```bash
scripts/rally-cleanup                    # 남은 리소스 목록 (현재 env)
scripts/rally-cleanup --delete           # 삭제; 다시 실행해 확인
scripts/rally-cleanup --any-run          # database 대조 없이 목록
scripts/rally-cleanup --env <name>       # 다른 environment
```

어느 디렉터리에서나 `rally-cleanup`으로 실행하려면(선택 사항, `rally-task`와
같은 방식이며 venv는 여전히 활성화해야 함):

```bash
sudo ln -s "$PWD/scripts/rally-cleanup" /usr/local/bin/rally-cleanup
```

같은 클라우드에서 Rally task가 실행 중일 때는 `--delete`를 쓰지 마십시오. 그
task가 사용 중인 리소스도 조건에 맞습니다. 종료 코드 0은 찾은 리소스가 없거나
모두 삭제되었고, 기록된 오류가 없다는 뜻입니다. 알려진 잔여 원인은
[ToDo.ko.md](ToDo.ko.md)에 있습니다.

## 참고

- Rally는 task 파일만 Jinja2로 렌더링합니다. Environment spec과 Heat template은
  일반 YAML로 사용됩니다.
- `VMTasks.dd_load_test`는 게스트 이미지에 `dc`, `top`, `free`가 필요한 스크립트를
  실행하므로 CirrOS에서 실패할 수 있습니다.
- Quota workload는 cleanup 시 quota를 기본값으로 초기화하므로 임시 project에서
  실행됩니다.

## 부록: pre-commit

테스트 실행에는 필요하지 않습니다. `.pre-commit-config.yaml`은 커밋할 때마다
hook 두 개를 실행합니다. `pre-commit`은 설정 1단계에서 함께 설치됩니다.

- [gitleaks](https://github.com/gitleaks/gitleaks): stage된 변경의 비밀 정보를
  막습니다. 기본 규칙이 놓치는 YAML `password` 값은 `.gitleaks.toml`에 추가한
  규칙으로 잡습니다.
- `forbid-credential-files`: `env*.yaml`, `*.sqlite`, `rally.conf`를 막습니다.

Hook은 추적 중이거나 stage된 파일만 검사하며, untracked 파일은 검사하지 않습니다.

```bash
pre-commit install          # clone마다 1회, .venv를 다시 만든 후에도 다시 실행
pre-commit run --all-files  # 선택: 첫 실행 시 hook을 내려받아 빌드
```
