# Rally-OpenStack-BMT

클라우드의 모든 OpenStack 서비스를 대상으로 기능 및 성능 테스트를 수행하는 단일
[Rally](https://rally.readthedocs.io/) task입니다. Kolla-Ansible 클라우드
(environment `OpenStack-Kolla-Single`)를 대상으로 개발 및 실행합니다.

## 파일

| 경로 | 용도 |
|---|---|
| `kolla-single-full.yaml.jinja.template` | Task (Rally task format v2, Jinja2 template). `kolla-single-full.yaml.jinja`로 복사해서 사용 |
| `templates/heat/` | Heat workload가 사용하는 Heat template |
| `plugins/` | Custom Rally scenario: 읽기 전용 API 부하(`ReadOnlyAPI.*`), `sleep` action을 지원하는 서버 bounce(`CustomNovaServers.boot_and_bounce_server`), 게스트 부팅 후 sleep을 지원하는 서버 resize와 volume attach/detach(`CustomNovaServers.resize_server`, `resize_shutoff_server`, `boot_server_attach_created_volume_and_resize`; `CustomCinderVolumes.create_and_attach_volume`, `create_snapshot_and_attach_volume`, `create_nested_snapshots_and_attach_volume`) |
| `bin/rally-task` | `rally task` wrapper(report)이자 잔여 리소스 cleanup 도구 ([rally-task](#rally-task), [Cleanup](#cleanup) 참고) |
| `bin/gen-workload-table` | Task에서 [workload 부록](#부록-workload-목록)을 생성 |
| `ToDo.md`, `ToDo.ko.md` | Task의 미해결 항목 |
| `env.yaml.template` | Rally environment spec 샘플 |
| `rally.conf.template` | Rally 설정 샘플 (database 위치) |
| `img/` | 이 README에 쓰인 report 스크린샷 |

`env.yaml`(인증 정보), `rally.sqlite`, `index.html`은 git에서 제외됩니다.
task 사본 `kolla-single-full.yaml.jinja`는 git에서 추적되므로 인증 정보를
넣지 마십시오. `env*.yaml` 형식의 추가 environment spec(예: `env.prod.yaml`)도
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

# 4. Task
cp kolla-single-full.yaml.jinja.template kolla-single-full.yaml.jinja
```

아래 명령은 이 사본을 실행합니다. 값은 `--task-args`([Task 인자](#task-인자)
참고)나 사본에서 바꿉니다. 새 버전을 받은 뒤에는 사본과 template을
비교하고(`diff kolla-single-full.yaml.jinja.template kolla-single-full.yaml.jinja`)
다시 복사하거나 병합하십시오.

## 사용법

venv를 활성화한 상태로 저장소 루트에서 실행합니다. Heat template과 plugin
경로는 현재 디렉터리 기준 상대 경로입니다.

```bash
rally --plugin-paths plugins task validate kolla-single-full.yaml.jinja
rally --plugin-paths plugins task start kolla-single-full.yaml.jinja
rally task report --out kolla-single-full.html    # 마지막 task의 report
./bin/rally-task cleanup                          # 남은 리소스 확인
```

`./bin/rally-task cleanup`은 실행 후 남은 리소스를 보여줍니다. `--delete`로
지우기 전에 [Cleanup](#cleanup)을 참고하십시오.

`--plugin-paths plugins`는 `plugins/`의 custom scenario를 불러옵니다(환경 변수
`RALLY_PLUGIN_PATHS=plugins`도 같음). 이 옵션이 없으면 검증이 "There is no
Scenario plugin `ReadOnlyAPI.keystone`" 오류로 실패합니다.

`rally task start`는 성공 시 0, SLA 실패 시 2를 반환합니다.
`rally task report`는 UUID를 생략하면 마지막으로 시작한 task를 사용합니다. 다른
task는 `rally task report <task-uuid> --out <file>`로 지정합니다(UUID는
`rally task list`로 확인).

### rally-task

`bin/rally-task`(Python)는 Rally에 포함되지 않은, 이 저장소의 `rally task`
wrapper입니다. Task를 이것으로 실행하는 것은 선택 사항이며, 잔여 리소스는 이것의
`cleanup`, `cleanup-force` 명령으로 지웁니다([Cleanup](#cleanup) 참고). 인자를
(자체 옵션 제외) `rally task`에 그대로 전달하고, 이 저장소의 `plugins/`를
`RALLY_PLUGIN_PATHS`에 추가하므로 `--plugin-paths`가 필요 없습니다. `start`/`restart` 후에는 report를
web root(기본값 `/var/www/html`, `RALLY_TASK_WEB_ROOT`로 변경 가능)에 같은 이름의
두 형식, `<확장자를 제외한 task 파일명>-<시작 시각>.html`과 `.json`으로 기록합니다.

- 시작 시각은 UTC입니다(`2026-12-06T15-54-48UTC`: ISO 8601에서 `:`를 `-`로 바꾼
  형식. `:`은 Windows 파일 이름, `scp`/`tar` 인자, 상대 URL에서 문제가 됨). 따라서
  이전 report는 남습니다.
- JSON 파일(HTML의 약 4배 크기)로 Rally database 없이도 report를 다시 만들 수
  있습니다: `rally task report <file>.json --out <file>.html`.
- `--index`(wrapper 자체 옵션이며 Rally에는 전달되지 않음)를 주면 web root의
  `index.html`도 HTML 파일로 링크합니다. 주지 않으면 `index.html`은 만들거나
  바꾸지 않습니다.
- `--cleanup` / `--cleanup-force`(wrapper 자체 옵션)를 주면 task 결과와 관계없이
  report 다음, 맨 마지막에 `cleanup --delete` / `cleanup-force --delete`를
  실행합니다. 실행에 `--env`를 주었다면 같은 값을 넘깁니다. 이번 실행뿐 아니라
  모든 실행의 잔여 리소스를 지우므로([Cleanup](#cleanup) 참고), 같은 클라우드에서
  다른 task가 실행 중일 때는 쓰지 마십시오. Task와 report는 성공했지만 cleanup이
  실패하거나 리소스가 남으면 종료 코드는 1입니다.
- 명령 없이 task 파일만 주면 거부합니다.

`rally`와 마찬가지로 venv를 활성화한 상태로 저장소 루트에서 실행하며, 자세한
내용은 `./bin/rally-task --help`로 확인합니다.

```bash
./bin/rally-task start kolla-single-full.yaml.jinja                # → /var/www/html/kolla-single-full-2026-12-06T15-54-48UTC.{html,json}
./bin/rally-task start --index kolla-single-full.yaml.jinja        # 같음, 그리고 index.html → HTML 파일
./bin/rally-task start --cleanup kolla-single-full.yaml.jinja      # 같음, 그 뒤 cleanup --delete
./bin/rally-task start --cleanup-force kolla-single-full.yaml.jinja  # 같음, 그 뒤 cleanup-force --delete
```

### Task 인자

`--task-args '{"name": value, ...}'`로 전달합니다.

| 인자 | 기본값 | 의미 |
|---|---|---|
| `image_name` | `cirros-0.6.3-x86_64` | 서버 이미지 |
| `flavor_name` | `m1.tiny` | 서버 flavor |
| `resize_flavor_name` | `m1.small` | Resize workload가 서버를 바꿀 flavor. 디스크를 포함해 `flavor_name`보다 커야 함 |
| `image_ssh_username` | `cirros` | 이미지의 SSH 사용자 |
| `floating_network` | `public-external-net` | 외부 네트워크 |
| `glance_image_location` | CirrOS 0.6.3 다운로드 URL | Glance workload가 업로드하는 qcow2 이미지: http(s) URL 또는 Rally 실행 호스트의 로컬 파일 경로 |
| `guest_boot_wait` | `60` | 서버 bounce, resize, volume detach workload가 stop, soft reboot, rescue, shelve, resize, volume detach 전에 게스트 부팅을 기다리는 시간(초). 이미지가 ACTIVE부터 로그인 프롬프트까지 걸리는 시간 이상 |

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
| 기능 `[F]` | `func_times` (2) | 85개 (그 외 34개는 1회 고정) | `func_times`회, 1개씩 |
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

기본 148개 workload: Keystone, Nova, Cinder, Neutron, Glance, Heat, Octavia,
Barbican, Gnocchi, quota, VM data plane(부팅, floating IP, SSH, metadata, dd 부하).
`[F]` workload는 기능 동작을 확인하고, `[P]` workload는 소요 시간을 측정합니다.
모든 workload의 SLA는 `failure_rate: max 0`입니다.

읽기 전용 API 부하(`plugins/readonly_api.py`의 `ReadOnlyAPI.*`)는 rally-openstack에
없는 부분을 채웁니다. 서비스마다 한 번의 반복에서 해당 서비스의 목록/조회 API를
admin으로 호출합니다(예: Neutron network, port, router, agent; Placement resource
provider, resource class, trait). 리소스를 만들지 않습니다. 각 호출은 report의
Details 탭에 atomic action으로 표시됩니다. 호출이 겹치더라도 Rally 자체의 조회
scenario(예: `NovaServers.list_servers`, `NovaHypervisors.*`,
`HeatStacks.list_stacks_and_resources`)는 유지합니다. 이들은 admin이 아닌
environment 사용자로 실행되고, 상당수는 목록 조회 이상(항목별 상세 조회, 검색,
context가 만든 데이터 조회)을 합니다.

제외 항목:

- Live/cold migration: compute 호스트가 2대 이상 필요하며, 현재 테스트
  클라우드는 1대. Resize는 Nova의 `allow_resize_to_same_host`가 켜져 있을 때만
  호스트 1대에서 실행됨.
- 현재 테스트 클라우드에 배포되지 않은 서비스: Designate, Ceilometer, Neutron
  BGPVPN, trunk extension, Neutron LBaaS.
- Aodh alarm: rally-openstack 4.1.0에 Rally scenario가 없음.
- rally-openstack 4.1.0에서 리소스를 남기는 scenario:
  `Octavia.*_pools`, `BarbicanOrders.create_key_and_delete`,
  `BarbicanContainers.create_and_add`.
- `NeutronNetworks.set_and_clear_router_gateway`: 외부 네트워크를 생성함.

자세한 내용은 task 파일 헤더에 있습니다. 전체 workload는
[부록: Workload 목록](#부록-workload-목록)에 있습니다.

## Cleanup

Rally는 자신이 만든 리소스(이름이 `s_rally_` 또는 `c_rally_`로 시작)를 삭제합니다.
Cleanup 실패는 경고 로그로만 남고 task를 실패시키지 않으므로, 실행 후마다 남은
리소스를 확인하십시오. `rally env cleanup`은 도움이 되지 않습니다.
rally-openstack 4.1.0에서 OpenStack 리소스를 하나도 지우지 않습니다.

`./bin/rally-task cleanup`(venv 활성화 상태)은 배포된 모든 서비스에 대해
rally-openstack 자체의 cleanup을 실행합니다. `--delete`를 주지 않으면 목록만
출력합니다. 다음 두 조건을 모두 만족하는 리소스를 고릅니다.

- 이름이 Rally 형식(`s_rally_<8>_<8>`, `c_rally_<8>_<8>`)임.
- 앞쪽 8자(리소스를 만든 workload UUID에서 옴)가 Rally database에 기록된
  실행과 일치함. 리소스마다 해당 task와 workload를 함께 출력합니다.

`cleanup-force`는 database 대조를 건너뛰어, database에 기록이 없는 실행(다른
database나 유실된 database, 삭제한 task)의 잔여 리소스도 고릅니다. 사람이 Rally
형식으로 이름 지은 리소스도 고르므로 `--delete`를 붙이기 전에 목록을
확인하십시오. Rally cleanup이라면 지웠을 이름 없는 리소스(예: Keystone EC2
credential)는 항상 건너뜁니다.

```bash
./bin/rally-task cleanup                   # 남은 리소스 목록 (현재 env)
./bin/rally-task cleanup --delete          # 삭제; 다시 실행해 확인
./bin/rally-task cleanup-force             # database 대조 없이 목록
./bin/rally-task cleanup-force --delete    # database 대조 없이 삭제
./bin/rally-task cleanup --env <name>      # 다른 environment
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

## 부록: Workload 목록

기본 task 인자 기준 148개 workload이며, report의 Task overview와 같은
순서입니다. Category는 report 왼쪽 메뉴의 항목이고, `-2`는 같은 scenario의 두
번째 workload입니다. 부하는 반복 횟수 × 동시 실행 수입니다. `[F]`는 기능 동작을
확인하고, `[P]`는 소요 시간을 측정합니다. 기본값이 꺼진 스위치
(`enable_nova_aggregate_hosts`)의 workload는 포함하지 않습니다. 표는
`bin/gen-workload-table`이 생성하므로 직접 수정하지 마십시오.

Task를 바꾼 뒤에는 다음과 같이 갱신합니다(venv 활성화 상태):

```bash
./bin/gen-workload-table --check   # 비교만 함; 다르면 종료 코드 1
./bin/gen-workload-table           # 두 README의 표를 다시 씀
```

- 유형과 목표 문구는 task에 있는 각 workload의 `description`,
  `"[F] English | Korean"`(또는 `[P]`)에서 가져오므로 task에서 고칩니다.
  형식이 다른 description이 있으면 스크립트가 실패합니다.
- 출력되는 workload 수와 반복 수가 [부하](#부하), [테스트 범위](#테스트-범위)의
  숫자와 다르면 직접 고칩니다.

<!-- workload-table:start -->
| Category / Scenario | 구분 | 부하 | 목표 |
|---|---|---|---|
| Authenticate / keystone | `[P]` | 100×10 | Keystone token 발급 처리량 |
| Authenticate / validate_<wbr>cinder | `[F]` | 2×1 | Cinder가 Keystone token을 수락하는지 |
| Authenticate / validate_<wbr>glance | `[F]` | 2×1 | Glance가 Keystone token을 수락하는지 |
| Authenticate / validate_<wbr>heat | `[F]` | 2×1 | Heat가 Keystone token을 수락하는지 |
| Authenticate / validate_<wbr>neutron | `[F]` | 2×1 | Neutron이 Keystone token을 수락하는지 |
| Authenticate / validate_<wbr>nova | `[F]` | 2×1 | Nova가 Keystone token을 수락하는지 |
| Authenticate / validate_<wbr>octavia | `[F]` | 2×1 | Octavia가 Keystone token을 수락하는지 |
| BarbicanContainers / create_<wbr>and_<wbr>delete | `[F]` | 2×1 | Generic container 생성/삭제 |
| BarbicanContainers / create_<wbr>certificate_<wbr>and_<wbr>delete | `[F]` | 2×1 | Certificate container 생성/삭제 |
| BarbicanContainers / create_<wbr>rsa_<wbr>and_<wbr>delete | `[F]` | 2×1 | RSA container 생성/삭제 |
| BarbicanContainers / list | `[F]` | 2×1 | Container 목록 조회 |
| BarbicanOrders / list | `[F]` | 2×1 | Order 목록 조회 |
| BarbicanSecrets / create_<wbr>and_<wbr>delete | `[P]` | 100×10 | Secret 생성/삭제 처리량 |
| BarbicanSecrets / create_<wbr>and_<wbr>get | `[F]` | 2×1 | Secret 생성 및 조회 |
| BarbicanSecrets / create_<wbr>and_<wbr>list | `[F]` | 2×1 | Secret 생성 및 목록 조회 |
| BarbicanSecrets / create_<wbr>symmetric_<wbr>and_<wbr>delete | `[F]` | 2×1 | 대칭 키 secret 생성/삭제 |
| CinderQos / create_<wbr>and_<wbr>get_<wbr>qos | `[F]` | 2×1 | QoS spec 생성 및 조회 |
| CinderQos / create_<wbr>and_<wbr>set_<wbr>qos | `[F]` | 2×1 | QoS spec 키 변경 |
| CinderQos / create_<wbr>qos_<wbr>associate_<wbr>and_<wbr>disassociate_<wbr>type | `[F]` | 1×1 | QoS와 volume type 연결/해제 |
| CinderVolumeBackups / create_<wbr>incremental_<wbr>volume_<wbr>backup | `[F]` | 1×1 | 증분 backup (cinder-backup) |
| CinderVolumeTypes / create_<wbr>and_<wbr>delete_<wbr>volume_<wbr>type | `[F]` | 2×1 | Volume type 생성/삭제 |
| CinderVolumeTypes / create_<wbr>and_<wbr>set_<wbr>volume_<wbr>type_<wbr>keys | `[F]` | 2×1 | Volume type extra spec 설정 |
| CinderVolumeTypes / create_<wbr>and_<wbr>update_<wbr>encryption_<wbr>type | `[F]` | 1×1 | Encryption type 변경 (LUKS) |
| CinderVolumeTypes / create_<wbr>volume_<wbr>type_<wbr>add_<wbr>and_<wbr>list_<wbr>type_<wbr>access | `[F]` | 2×1 | Private volume type 접근 권한 |
| CinderVolumeTypes / create_<wbr>volume_<wbr>type_<wbr>and_<wbr>encryption_<wbr>type | `[F]` | 2×1 | Encryption type 생성 |
| CinderVolumes / create_<wbr>and_<wbr>accept_<wbr>transfer | `[F]` | 2×1 | Volume transfer 생성 및 수락 |
| CinderVolumes / create_<wbr>and_<wbr>delete_<wbr>snapshot | `[F]` | 2×1 | Snapshot 생성/삭제 |
| CinderVolumes / create_<wbr>and_<wbr>delete_<wbr>volume | `[P]` | 20×4 | 빈 volume 생성/삭제 시간 |
| CinderVolumes / create_<wbr>and_<wbr>delete_<wbr>volume-2 | `[P]` | 20×4 | 이미지 기반 volume 생성/삭제 시간 |
| CinderVolumes / create_<wbr>and_<wbr>extend_<wbr>volume | `[F]` | 2×1 | Volume 확장 |
| CinderVolumes / create_<wbr>and_<wbr>restore_<wbr>volume_<wbr>backup | `[F]` | 1×1 | Backup 및 복원 (cinder-backup) |
| CinderVolumes / create_<wbr>and_<wbr>update_<wbr>volume | `[F]` | 2×1 | Volume 이름과 설명 변경 |
| CinderVolumes / create_<wbr>and_<wbr>upload_<wbr>volume_<wbr>to_<wbr>image | `[F]` | 1×1 | Volume을 Glance 이미지로 업로드 |
| CinderVolumes / create_<wbr>volume_<wbr>and_<wbr>clone | `[F]` | 2×1 | Volume 복제 |
| CinderVolumes / create_<wbr>volume_<wbr>and_<wbr>update_<wbr>readonly_<wbr>flag | `[F]` | 2×1 | 읽기 전용 플래그 |
| CinderVolumes / create_<wbr>volume_<wbr>from_<wbr>snapshot | `[F]` | 2×1 | Snapshot에서 volume 생성 |
| CinderVolumes / modify_<wbr>volume_<wbr>metadata | `[F]` | 2×1 | Volume metadata 설정/삭제 |
| CustomCinderVolumes / create_<wbr>and_<wbr>attach_<wbr>volume | `[F]` | 1×1 | 서버에 volume 연결 |
| CustomCinderVolumes / create_<wbr>nested_<wbr>snapshots_<wbr>and_<wbr>attach_<wbr>volume | `[F]` | 1×1 | 중첩 snapshot을 서버에 연결 |
| CustomCinderVolumes / create_<wbr>snapshot_<wbr>and_<wbr>attach_<wbr>volume | `[F]` | 1×1 | Volume snapshot 후 연결 |
| CustomNovaServers / boot_<wbr>and_<wbr>bounce_<wbr>server | `[F]` | 1×1 | 서버 stop/start, reboot, pause, suspend, lock, rescue, shelve |
| CustomNovaServers / boot_<wbr>server_<wbr>attach_<wbr>created_<wbr>volume_<wbr>and_<wbr>resize | `[F]` | 1×1 | Volume을 연결한 서버 resize 후 confirm |
| CustomNovaServers / resize_<wbr>server | `[F]` | 1×1 | 실행 중인 서버 resize 후 confirm |
| CustomNovaServers / resize_<wbr>shutoff_<wbr>server | `[F]` | 1×1 | 정지한 서버 resize 후 confirm |
| GlanceImages / create_<wbr>and_<wbr>deactivate_<wbr>image | `[F]` | 1×1 | 이미지 비활성화 |
| GlanceImages / create_<wbr>and_<wbr>delete_<wbr>image | `[P]` | 20×4 | 이미지 업로드/삭제 시간 |
| GlanceImages / create_<wbr>and_<wbr>download_<wbr>image | `[F]` | 1×1 | 이미지 다운로드 |
| GlanceImages / create_<wbr>and_<wbr>update_<wbr>image | `[F]` | 1×1 | 이미지 업로드 및 변경 |
| GlanceImages / create_<wbr>image_<wbr>and_<wbr>boot_<wbr>instances | `[F]` | 1×1 | 이미지 업로드 후 서버 2대 부팅 |
| GlanceImages / import_<wbr>and_<wbr>delete_<wbr>image | `[F]` | 1×1 | Interoperable image import (glance-direct) |
| GlanceImages / list_<wbr>images | `[P]` | 100×10 | 이미지 목록 조회 처리량 |
| Gnocchi / get_<wbr>status | `[F]` | 2×1 | 측정값 처리 상태 조회 |
| Gnocchi / list_<wbr>capabilities | `[F]` | 2×1 | 집계 방식 목록 조회 |
| GnocchiArchivePolicy / create_<wbr>delete_<wbr>archive_<wbr>policy | `[F]` | 2×1 | Archive policy 생성/삭제 |
| GnocchiArchivePolicyRule / create_<wbr>delete_<wbr>archive_<wbr>policy_<wbr>rule | `[F]` | 2×1 | Archive policy rule 생성/삭제 |
| GnocchiMetric / create_<wbr>delete_<wbr>metric | `[P]` | 100×10 | Metric 생성/삭제 처리량 |
| GnocchiResource / create_<wbr>delete_<wbr>resource | `[F]` | 2×1 | Resource 생성/삭제 |
| GnocchiResourceType / create_<wbr>delete_<wbr>resource_<wbr>type | `[F]` | 2×1 | Resource type 생성/삭제 |
| HeatStacks / create_<wbr>and_<wbr>delete_<wbr>stack | `[F]` | 1×1 | Network, 서버, 연결된 volume이 있는 stack |
| HeatStacks / create_<wbr>and_<wbr>delete_<wbr>stack-2 | `[P]` | 20×4 | Stack 생성/삭제 시간 (클라우드 리소스 없음) |
| HeatStacks / create_<wbr>and_<wbr>list_<wbr>stack | `[F]` | 2×1 | Stack 생성 및 목록 조회 |
| HeatStacks / create_<wbr>check_<wbr>delete_<wbr>stack | `[F]` | 2×1 | Stack check |
| HeatStacks / create_<wbr>snapshot_<wbr>restore_<wbr>delete_<wbr>stack | `[F]` | 2×1 | Stack snapshot 및 복원 |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>list_<wbr>output | `[F]` | 2×1 | Stack output 목록 조회 |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>list_<wbr>output_<wbr>via_<wbr>API | `[F]` | 2×1 | Stack output 목록 조회 (output API) |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>scale | `[F]` | 1×1 | Auto scaling: policy webhook으로 scale up |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>scale-2 | `[F]` | 1×1 | Auto scaling: policy webhook으로 scale down |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>show_<wbr>output | `[F]` | 2×1 | Stack output 조회 |
| HeatStacks / create_<wbr>stack_<wbr>and_<wbr>show_<wbr>output_<wbr>via_<wbr>API | `[F]` | 2×1 | Stack output 조회 (output API) |
| HeatStacks / create_<wbr>suspend_<wbr>resume_<wbr>delete_<wbr>stack | `[F]` | 2×1 | Stack suspend 및 resume |
| HeatStacks / create_<wbr>update_<wbr>delete_<wbr>stack | `[F]` | 2×1 | Stack 변경 |
| HeatStacks / list_<wbr>stacks_<wbr>and_<wbr>events | `[F]` | 2×1 | Stack event 목록 조회 |
| HeatStacks / list_<wbr>stacks_<wbr>and_<wbr>resources | `[F]` | 2×1 | Stack resource 목록 조회 |
| KeystoneBasic / add_<wbr>and_<wbr>remove_<wbr>user_<wbr>role | `[F]` | 2×1 | Role 할당 추가/제거 |
| KeystoneBasic / authenticate_<wbr>user_<wbr>and_<wbr>validate_<wbr>token | `[P]` | 100×10 | Token 발급 및 검증 처리량 |
| KeystoneBasic / create_<wbr>add_<wbr>and_<wbr>list_<wbr>user_<wbr>roles | `[F]` | 2×1 | 사용자 role 추가 및 목록 조회 |
| KeystoneBasic / create_<wbr>and_<wbr>delete_<wbr>ec2credential | `[F]` | 2×1 | EC2 credential 생성/삭제 |
| KeystoneBasic / create_<wbr>and_<wbr>delete_<wbr>role | `[F]` | 2×1 | Role 생성/삭제 |
| KeystoneBasic / create_<wbr>and_<wbr>delete_<wbr>service | `[F]` | 2×1 | Service catalog 항목 생성/삭제 |
| KeystoneBasic / create_<wbr>and_<wbr>list_<wbr>users | `[F]` | 2×1 | 사용자 생성 및 목록 조회 |
| KeystoneBasic / create_<wbr>and_<wbr>update_<wbr>user | `[F]` | 2×1 | 사용자 변경 |
| KeystoneBasic / create_<wbr>update_<wbr>and_<wbr>delete_<wbr>tenant | `[F]` | 2×1 | Project 생성/변경/삭제 |
| KeystoneBasic / create_<wbr>user_<wbr>set_<wbr>enabled_<wbr>and_<wbr>delete | `[F]` | 2×1 | 사용자 활성화/비활성화 |
| KeystoneBasic / create_<wbr>user_<wbr>update_<wbr>password | `[F]` | 2×1 | 사용자 비밀번호 변경 |
| KeystoneBasic / get_<wbr>entities | `[F]` | 2×1 | ID로 project, 사용자, role, service 조회 |
| NeutronNetworks / associate_<wbr>and_<wbr>dissociate_<wbr>floating_<wbr>ips | `[F]` | 2×1 | Floating IP 연결/해제 |
| NeutronNetworks / create_<wbr>and_<wbr>bind_<wbr>ports | `[F]` | 2×1 | Port를 agent 호스트에 바인딩 |
| NeutronNetworks / create_<wbr>and_<wbr>delete_<wbr>floating_<wbr>ips | `[P]` | 20×4 | Floating IP 생성/삭제 시간 |
| NeutronNetworks / create_<wbr>and_<wbr>delete_<wbr>networks | `[P]` | 20×4 | Network 생성/삭제 시간 |
| NeutronNetworks / create_<wbr>and_<wbr>delete_<wbr>ports | `[P]` | 20×4 | Port 생성/삭제 시간 |
| NeutronNetworks / create_<wbr>and_<wbr>delete_<wbr>routers | `[P]` | 20×2 | Router 생성/삭제 시간 |
| NeutronNetworks / create_<wbr>and_<wbr>update_<wbr>networks | `[F]` | 2×1 | Network 변경 |
| NeutronNetworks / create_<wbr>and_<wbr>update_<wbr>ports | `[F]` | 2×1 | Port 변경 |
| NeutronNetworks / create_<wbr>and_<wbr>update_<wbr>routers | `[F]` | 2×1 | Router 변경 |
| NeutronNetworks / create_<wbr>and_<wbr>update_<wbr>subnets | `[F]` | 2×1 | Subnet 변경 |
| NeutronNetworks / list_<wbr>agents | `[F]` | 2×1 | Agent 목록 조회 |
| NeutronSecurityGroup / create_<wbr>and_<wbr>delete_<wbr>security_<wbr>group_<wbr>rule | `[F]` | 2×1 | Security group rule 생성/삭제 |
| NeutronSecurityGroup / create_<wbr>and_<wbr>update_<wbr>security_<wbr>groups | `[F]` | 2×1 | Security group 변경 |
| NovaAggregates / create_<wbr>and_<wbr>delete_<wbr>aggregate | `[F]` | 2×1 | Aggregate 생성/삭제 |
| NovaAvailabilityZones / list_<wbr>availability_<wbr>zones | `[F]` | 2×1 | Availability zone 목록 조회 |
| NovaFlavors / create_<wbr>and_<wbr>delete_<wbr>flavor | `[F]` | 2×1 | Flavor 생성/삭제 |
| NovaFlavors / create_<wbr>flavor_<wbr>and_<wbr>add_<wbr>tenant_<wbr>access | `[F]` | 2×1 | Private flavor 접근 권한 |
| NovaFlavors / create_<wbr>flavor_<wbr>and_<wbr>set_<wbr>keys | `[F]` | 2×1 | Flavor extra spec 설정 |
| NovaHypervisors / list_<wbr>and_<wbr>get_<wbr>hypervisors | `[F]` | 2×1 | Hypervisor 목록 및 상세 조회 |
| NovaHypervisors / list_<wbr>and_<wbr>get_<wbr>uptime_<wbr>hypervisors | `[F]` | 2×1 | Hypervisor uptime 조회 |
| NovaHypervisors / list_<wbr>and_<wbr>search_<wbr>hypervisors | `[F]` | 2×1 | 호스트 이름으로 hypervisor 검색 |
| NovaHypervisors / statistics_<wbr>hypervisors | `[F]` | 2×1 | Hypervisor 통계 조회 |
| NovaKeypair / boot_<wbr>and_<wbr>delete_<wbr>server_<wbr>with_<wbr>keypair | `[F]` | 1×1 | Keypair로 서버 부팅 |
| NovaKeypair / create_<wbr>and_<wbr>delete_<wbr>keypair | `[F]` | 2×1 | Keypair 생성/삭제 |
| NovaServerGroups / create_<wbr>and_<wbr>delete_<wbr>server_<wbr>group | `[F]` | 2×1 | Server group 생성/삭제 |
| NovaServers / boot_<wbr>and_<wbr>delete_<wbr>multiple_<wbr>servers | `[P]` | 5×1 | 한 번의 요청으로 여러 서버 부팅 |
| NovaServers / boot_<wbr>and_<wbr>delete_<wbr>server | `[P]` | 20×4 | 서버 부팅/삭제 시간 (이미지 기반) |
| NovaServers / boot_<wbr>and_<wbr>get_<wbr>console_<wbr>output | `[F]` | 1×1 | 서버 console 출력 조회 |
| NovaServers / boot_<wbr>and_<wbr>get_<wbr>console_<wbr>url | `[F]` | 1×1 | noVNC console URL 조회 |
| NovaServers / boot_<wbr>and_<wbr>rebuild_<wbr>server | `[F]` | 1×1 | 서버 rebuild |
| NovaServers / boot_<wbr>and_<wbr>update_<wbr>server | `[F]` | 1×1 | 서버 이름과 설명 변경 |
| NovaServers / boot_<wbr>server_<wbr>and_<wbr>attach_<wbr>interface | `[F]` | 1×1 | Network interface hot-plug |
| NovaServers / boot_<wbr>server_<wbr>associate_<wbr>and_<wbr>dissociate_<wbr>floating_<wbr>ip | `[F]` | 1×1 | 서버에 floating IP 연결/해제 |
| NovaServers / boot_<wbr>server_<wbr>attach_<wbr>created_<wbr>volume_<wbr>and_<wbr>extend | `[F]` | 1×1 | 실행 중인 서버에 연결된 volume 확장 |
| NovaServers / boot_<wbr>server_<wbr>attach_<wbr>volume_<wbr>and_<wbr>list_<wbr>attachments | `[F]` | 1×1 | Volume 2개 연결 및 연결 목록 조회 |
| NovaServers / boot_<wbr>server_<wbr>from_<wbr>volume_<wbr>and_<wbr>delete | `[P]` | 15×4 | 서버 부팅/삭제 시간 (volume 기반) |
| NovaServers / boot_<wbr>server_<wbr>from_<wbr>volume_<wbr>and_<wbr>resize | `[F]` | 1×1 | Volume 기반 서버 resize 후 confirm |
| NovaServers / boot_<wbr>server_<wbr>from_<wbr>volume_<wbr>snapshot | `[F]` | 1×1 | Volume snapshot에서 부팅 |
| NovaServers / list_<wbr>servers | `[P]` | 100×10 | 서버 목록 조회 처리량 |
| NovaServers / snapshot_<wbr>server | `[F]` | 1×1 | 서버 snapshot 후 그 이미지로 부팅 |
| NovaServices / list_<wbr>services | `[F]` | 2×1 | Compute service 목록 조회 |
| Octavia / create_<wbr>and_<wbr>delete_<wbr>loadbalancers | `[P]` | 2×1 | Load balancer 프로비저닝 시간 |
| Octavia / create_<wbr>and_<wbr>stats_<wbr>loadbalancers | `[F]` | 1×1 | Load balancer(amphora) 생성 및 통계 조회 |
| Octavia / create_<wbr>and_<wbr>update_<wbr>loadbalancers | `[F]` | 1×1 | Load balancer 변경 (리소스 남음, ToDo 참고) |
| Quotas / cinder_<wbr>get | `[F]` | 2×1 | Cinder quota 조회 |
| Quotas / cinder_<wbr>update | `[F]` | 2×1 | Cinder quota 변경 |
| Quotas / cinder_<wbr>update_<wbr>and_<wbr>delete | `[F]` | 2×1 | Cinder quota 변경 및 초기화 |
| Quotas / neutron_<wbr>update | `[F]` | 2×1 | Neutron quota 변경 |
| Quotas / nova_<wbr>get | `[F]` | 2×1 | Nova quota 조회 |
| Quotas / nova_<wbr>update | `[F]` | 2×1 | Nova quota 변경 |
| Quotas / nova_<wbr>update_<wbr>and_<wbr>delete | `[F]` | 2×1 | Nova quota 변경 및 초기화 |
| ReadOnlyAPI / barbican | `[P]` | 100×10 | 조회 API 부하: secret, container, order |
| ReadOnlyAPI / cinder | `[P]` | 100×10 | 조회 API 부하: volume, snapshot, backup, type, QoS, service, zone |
| ReadOnlyAPI / glance | `[P]` | 100×10 | 조회 API 부하: image, store |
| ReadOnlyAPI / gnocchi | `[P]` | 100×10 | 조회 API 부하: metric, resource, type, policy, rule, status |
| ReadOnlyAPI / heat | `[P]` | 100×10 | 조회 API 부하: stack, resource type, template version, service |
| ReadOnlyAPI / keystone | `[P]` | 100×10 | 조회 API 부하: project, user, role, service, endpoint |
| ReadOnlyAPI / neutron | `[P]` | 100×10 | 조회 API 부하: network, subnet, port, router, floating IP, security group·rule, agent, extension |
| ReadOnlyAPI / nova | `[P]` | 100×10 | 조회 API 부하: server, flavor, keypair, server group, zone, hypervisor, service, aggregate |
| ReadOnlyAPI / octavia | `[P]` | 100×10 | 조회 API 부하: load balancer, listener, pool, health monitor, amphora, provider, flavor |
| ReadOnlyAPI / placement | `[P]` | 100×10 | 조회 API 부하: resource provider, resource class, trait |
| VMTasks / boot_<wbr>runcommand_<wbr>delete | `[F]` | 2×1 | 부팅, floating IP, SSH, metadata service, 삭제 |
| VMTasks / dd_<wbr>load_<wbr>test | `[P]` | 2×1 | 게스트 내부 dd 쓰기/읽기 부하 |
<!-- workload-table:end -->
