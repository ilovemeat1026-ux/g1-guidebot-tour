# 上传清单：只含「当前实跑」整套流程的文件

> 这份清单**只列本次从头到尾实跑用到的文件**（建图 → 采点/改点 → 起栈 → 导览 + 工具）。
> 旧的 `tourtest1~11.py`、`tour0X.sh`、`run.sh`、`*_04/_05/_06_*`、旧的 bridge/guard 版本、旧地图/旧路线、各种 `check_*.py` 实验脚本**都不需要**，不要上传。
> 所有路径相对 `~/GuideBot/nav2_work`（`env.sh` 在其上一级 `~/GuideBot/`）。

---

## 1. 必需文件（缺一个流程就跑不起来）

### 根目录
| 文件 | 作用 |
|---|---|
| `mapping.sh` | 建图入口（start/rviz/save/stop） |
| `run_guard_055_squeeze_07_turn.sh` | 导航栈入口（start/rviz/stop），`source ../env.sh` |
| `Dockerfile` | 构建 `guidebot-nav2:humble` 镜像（环境依赖） |

### `scripts/` — 建图链
| 文件 | 作用 |
|---|---|
| `container_mapping.sh` | 建图容器内入口（slam_toolbox） |
| `host_sensor_bridge.py` | 宿主传感器转发 |
| `container_sensor_bridge.py` | 容器传感器接收 |
| `mapping_inputs.py` | 点云/里程计输入整理 |
| `sensor_clock.py` | `mapping_inputs` 的时间同步（被 import） |
| `ground_filter.py` | `mapping_inputs` 的地面滤波（被 import） |
| `isolated_point_filter.py` | `mapping_inputs` 的孤立点滤波（被 import） |

### `scripts/` — 导航链
| 文件 | 作用 |
|---|---|
| `container_navigation_speed04_guard_055_squeeze_07_turn.sh` | 导航容器内入口 |
| `nav2_localization.launch.py` | map_server + AMCL |
| `maintain_motion_localization.py` | 运动中维持定位 |
| `nav2_speed04_guard_055_squeeze_07_turn.launch.py` | Nav2 栈 launch |
| `velocity_guard_turn4.py` | 容器内速度护栏 |
| `capture_preview_goal.py` | 订阅 /plan 写选中终点 |

### `scripts/` — 采点 / 改点
| 文件 | 作用 |
|---|---|
| `route_points.py` | new/record/list/delete/order |
| `clear_on_capture.py` | 录点自动清代价地图 |

### `scripts/` — 导览
| 文件 | 作用 |
|---|---|
| `tourtest12.py` | 主导览 runner（现役“非常好”版） |
| `crowd_heading2.py` | 到站人群方位检测 |
| `station_relocalization.py` | 有界重定位（`--relocalize apply` 时被调用） |
| `host_velocity_bridge_turn4.py` | 宿主速度桥（sport API 20Hz） |
| `velocity_policy.py` | `host_velocity_bridge_turn4` 依赖 |
| `motion_interlock.py` | 健康/锁存（被 import） |
| `navigation_health.py` | 健康检查基类（被 import） |
| `navigation_health_turn09.py` | `tourtest12` 用的健康子类（被 import） |

### `scripts/` — 工具
| 文件 | 作用 |
|---|---|
| `tour_ctl.py` | status/next/stop |
| `bridge_enable.py` | 使能/急停/状态 |
| `cancel_preview_goals.py` | 取消挂起的导航目标 |
| `read_amcl_pose.py` | 读 /amcl_pose |
| `set_initial_pose.py` | 命令行重设初始位姿（可选恢复用） |

### `config/`
| 文件 | 作用 |
|---|---|
| `cyclone_preview.xml` | DDS 配置（建图/导航容器都用） |
| `slam.yaml` | slam_toolbox 参数 |
| `mapping_competition.rviz` | 建图 RViz |
| `navigation_preview.rviz` | 导航 RViz |
| `nav2_preview.yaml` | AMCL 参数 |
| `nav2_speed04_guard_055_squeeze_07_turn.yaml` | Nav2 参数 |
| `navigation_guard_holdpath_timing.xml` | 导航行为树 |
| `navigation_through_preview.xml` | through 行为树 |

### `maps/` 与 `logs/`
| 文件 | 作用 |
|---|---|
| `maps/lab_20261130.yaml` | 当前地图 |
| `maps/lab_20261130.pgm` | 当前地图图像 |
| `logs/lab_route_20261130.json` | 当前 6 点路线 |

### 仓库外
| 文件 | 作用 |
|---|---|
| `~/GuideBot/env.sh` | Foxy + Unitree DDS 环境（`run_guard` 与 `tourtest12` 都需要） |

---

## 2. 可选文件（只有满足条件才要）
| 文件 | 何时需要 |
|---|---|
| `config/isolated_point_filter.yaml` | 仅当设 `GUIDEBOT_ISOLATED_FILTER=1`（默认 0，不用） |
| `scripts/host_velocity_bridge_turn3.py` | 仅当用 `--turn-floor ≤.6 且 --max-forward >.5` |
| `scripts/host_velocity_bridge_turn2.py` | 仅当用 `--max-forward ≤.5` |
| `run_guard_055_squeeze_07_turn_amcl.sh` + `scripts/nav2_localization_amcl.launch.py` + `config/nav2_preview_amcl.yaml` | 仅当要试实验版 AMCL（B 变体） |
| `PIPELINE_GUIDE.md` / `UPLOAD_MANIFEST.md` | 文档，建议一起传 |

> 现役命令 `--max-forward .8 --turn-floor .8` 只会选 `host_velocity_bridge_turn4.py`，turn2/turn3 用不到。

---

## 3. 明确不要上传（旧/实验，已被取代）
- runner：`tourtest1~11.py`、`tourtest9_robot.py`、`run_tour_nav.py`、`run_nav_trial_guard*.py`
- 旧一键脚本：`tour06.sh`、`tour08.sh`、`tour09.sh`、`run.sh`、`run_guard*.sh`(除 07_turn)、其它 `run_guard_0X*.sh`
- 旧栈/配置：`container_navigation_*`(除 07_turn)、`nav2_*_055_squeeze_0[1-6]*`、`nav2_speed04_guard*.launch.py` 旧版、`config/nav2_speed*_0[1-6]*.yaml` 等
- 旧 bridge/guard：`host_velocity_bridge_turn.py`、`velocity_guard.py/turn.py/turn3.py`、`velocity_guard_turn4.py` 之外
- 旧人群检测：`crowd_heading.py`（现役是 `crowd_heading2.py`）
- 旧地图/旧路线：`maps/lab_20261125.*`、`maps/stationary_check_*`、`logs/tour_route*.json`
- 实验/调试：`check_*.py`、`probe_guard.py`、`watch_tour_status.py`、`tour_watch.py`、`capture_return_point.py`、`capture_tour_route.py`、`validate_inside_image.py`
- 其它：`*.md` 里除 `PIPELINE_GUIDE.md`/`UPLOAD_MANIFEST.md` 外的历史记录、`logs/` 里的运行日志、`backups/`、`runtime/`

---

## 4. 一键组装干净目录（在机器人上跑）

```bash
cd ~/GuideBot/nav2_work
R=release_latest
rm -rf "$R"
mkdir -p "$R/scripts" "$R/config" "$R/maps" "$R/logs"

cp mapping.sh run_guard_055_squeeze_07_turn.sh Dockerfile PIPELINE_GUIDE.md UPLOAD_MANIFEST.md "$R"/
cp ../env.sh "$R"/env.sh

cp scripts/host_sensor_bridge.py scripts/container_sensor_bridge.py scripts/container_mapping.sh \
   scripts/container_navigation_speed04_guard_055_squeeze_07_turn.sh scripts/mapping_inputs.py \
   scripts/sensor_clock.py scripts/ground_filter.py scripts/isolated_point_filter.py \
   scripts/nav2_localization.launch.py scripts/maintain_motion_localization.py \
   scripts/nav2_speed04_guard_055_squeeze_07_turn.launch.py scripts/velocity_guard_turn4.py \
   scripts/capture_preview_goal.py scripts/route_points.py scripts/clear_on_capture.py \
   scripts/tourtest12.py scripts/crowd_heading2.py scripts/station_relocalization.py \
   scripts/host_velocity_bridge_turn4.py scripts/velocity_policy.py scripts/motion_interlock.py \
   scripts/navigation_health.py scripts/navigation_health_turn09.py scripts/cancel_preview_goals.py \
   scripts/tour_ctl.py scripts/bridge_enable.py scripts/read_amcl_pose.py scripts/set_initial_pose.py \
   "$R"/scripts/

cp config/cyclone_preview.xml config/slam.yaml config/mapping_competition.rviz config/navigation_preview.rviz \
   config/nav2_preview.yaml config/nav2_speed04_guard_055_squeeze_07_turn.yaml \
   config/navigation_guard_holdpath_timing.xml config/navigation_through_preview.xml "$R"/config/

cp maps/lab_20261130.yaml maps/lab_20261130.pgm "$R"/maps/
cp logs/lab_route_20261130.json "$R"/logs/

echo "=== 组装完成，文件数：$(find "$R" -type f | wc -l) ==="
find "$R" -type f | sort
```

之后在 `release_latest/` 里 `git init`（或把它当作新仓库内容）→ commit → push 即可。
`env.sh` 进仓库后，队友克隆下来的布局是 `<repo>/env.sh` + `<repo>/mapping.sh`…，与机器人一致，直接能跑。
