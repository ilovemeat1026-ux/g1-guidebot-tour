# G1 展厅导览 · 全流程脚本与命令手册

> 从 **建图 → 采点 → 修改点 → 启动导航栈 → 导览** 一条龙的脚本、命令与易错点。
> 所有命令均在机器人 `~/GuideBot/nav2_work` 下执行。当前实测地图 `lab_20261130`、路线 `logs/lab_route_20261130.json`（6 点）。

---

## 0. 环境与前提

| 项 | 值 |
|---|---|
| 机器人（Tailscale） | `lxy@100.101.36.77`，密码 `123` |
| 机器人（局域网） | `lxy@192.168.1.153`（二选一） |
| 必须带图形转发登录 | `ssh -XC lxy@100.101.36.77`（RViz 需要 `-X`） |
| 工作目录 | `cd ~/GuideBot/nav2_work` |
| 环境变量 | `source ~/GuideBot/env.sh`（导览脚本、速度桥需要） |
| 导航容器 | `guidebot-nav-guard`（导航栈） |
| 建图容器 | `guidebot-mapping`（建图，与导航栈**互斥**） |
| 容器内 ROS 域名 | `ROS_DOMAIN_ID=42`（`docker run` 已注入，`docker exec` 自动继承） |
| 期望机器人 FSM | `801`（实跑必须；任何时刻不改机器人模式/FSM） |
| 遥控器 | **实跑导览必须拿在手上**，随时能急停 |

**持久化：** SSH 一断，脚本的 EXIT trap 会停栈，所以导航栈和导览务必放在 `tmux` 里跑，或导览用 `setsid nohup ... </dev/null &`。三个窗口流程：
- **窗口①** 启动导航栈（长时间前台，用 tmux）
- **窗口②** RViz（另开终端 `ssh -XC`）
- **窗口③** 导览/采点命令（`setsid nohup` 后台）

---

## 1. 建图（重新画地图时）

建图与导航栈互斥：建图前先 `./run_guard_055_squeeze_07_turn.sh stop` 停掉导航容器。

```bash
# 窗口①：启动建图容器（slam_toolbox online_async + 传感器桥）
bash mapping.sh start

# 窗口②：打开 RViz 看建图效果（必须 ssh -XC 登录）
bash mapping.sh rviz

# 用遥控器把机器人慢慢走遍整个场地；RViz 里地图逐步补全
# 走完后保存（名字只能用字母/数字/下划线/短横线；同名会拒绝覆盖）
bash mapping.sh save lab_20261130

# 确认保存成功后再停
bash mapping.sh stop
```

保存产物：`maps/lab_20261130.yaml` + `maps/lab_20261130.pgm`。
- `save` 内部执行：`docker exec guidebot-mapping ros2 run nav2_map_server map_saver_cli -f /work/maps/<名字>`
- **同名地图拒绝覆盖**，要重画请换名或先手动移走旧文件。

---

## 2. 启动导航栈 + 定位

```bash
# 窗口①（tmux 内）：启动 07_turn 导航栈，参数是地图名（不要带 .yaml）
./run_guard_055_squeeze_07_turn.sh start lab_20261130

# 窗口②：RViz 看定位与代价地图（ssh -XC）
./run_guard_055_squeeze_07_turn.sh rviz
# 在 RViz 顶部用 "2D Pose Estimate" 在地图上点出机器人真实位置朝向，让 AMCL 收敛
```

- 默认地图是 `lab_20261125`，**务必显式传当前地图名**。
- 实验版 AMCL（光束更密、粒子更多，仅定位更准，与人脸朝向逻辑无关）换入口：`./run_guard_055_squeeze_07_turn_amcl.sh start lab_20261130`。
- 该入口**不启动硬件速度桥**，所以单跑导航栈机器人不会动；采点时只规划不前进。

停止：
```bash
./run_guard_055_squeeze_07_turn.sh stop
```

---

## 3. 采点（录路线点位）

前提：导航栈已起、已在 RViz 完成 `2D Pose Estimate` 定位。

```bash
# ① 新建路线文件（独占创建，已存在会报错；--map 必须是 maps/ 下已有地图名）
python3 scripts/route_points.py new --map lab_20261130 --route logs/lab_route_20261130.json

# ②（可选）录点时自动清代价地图：每产生一条新规划就清一次 global/local costmap，
#    避免旧障碍残影挡住新点。另开终端常驻。
python3 scripts/clear_on_capture.py

# ③ 每录一个点：
#   - 在 RViz 用 "Nav2 Goal" 在地图上点到想停的位置并拖出朝向 → 出现规划路径 (/plan)
#   - capture_preview_goal.py 会把这条规划终点写进 logs/selected_goal.json
#   - 立刻执行 record（receipt 必须 ≤120 s 内新鲜，超时报错重录）
python3 scripts/route_points.py record p1 --route logs/lab_route_20261130.json
python3 scripts/route_points.py record p2 --route logs/lab_route_20261130.json
python3 scripts/route_points.py record p3 --route logs/lab_route_20261130.json
python3 scripts/route_points.py record p4 --route logs/lab_route_20261130.json
python3 scripts/route_points.py record p5 --route logs/lab_route_20261130.json
python3 scripts/route_points.py record p6 --route logs/lab_route_20261130.json

# ④ 查看已录点位
python3 scripts/route_points.py list --route logs/lab_route_20261130.json
```

- 录的坐标来自 `/plan` 终点（即你点击的 Nav2 Goal 位置+朝向），不是机器人当前位姿。
- 每段路线规划前建议先让机器人停在上一站附近，规划路径更贴近真实行驶。

---

## 4. 修改点（改位置 / 增 / 删 / 改顺序）

全部用同一个 `route_points.py`，操作同一个 `--route` 文件（既有的点**原地覆盖**，不会重复）。

路线文件本身**不用重建**——`new` 只在第一次建路线时用一次，之后改点都直接 `record/delete/order`。

```bash
R=logs/lab_route_20261130.json     # 下面都用这个变量，等价于每次写 --route logs/...

# ① 改某个点的位置/朝向 = 覆盖重录
#    RViz 里重新 Nav2 Goal 点到新位置（拖出朝向）→ 出现 /plan → 同名 record 覆盖旧点
python3 scripts/route_points.py record p3 --route $R

# ② 增加一个新点 = 用没出现过的名字 record（不存在就自动追加到末尾）
python3 scripts/route_points.py record p7 --route $R
#    想插在中间，追加后再用 order 调顺序（见④）

# ③ 删除一个点
python3 scripts/route_points.py delete p5 --route $R

# ④ 调整巡游顺序（必须把“当前现有全部点名”各列一次，缺/多/名字错都报错）
#    删过点的话，order 里就别再带已删除的名字
python3 scripts/route_points.py order p1 p2 p3 p4 p6 --route $R

# ⑤ 核对结果（数量、顺序、每点的 x/y/yaw）
python3 scripts/route_points.py list --route $R
```

要点：
- **改位置不用重录整条路线**，`record` 同名即覆盖那一个点。
- **增点**用新名字 `record` 追加；要放进中间需再 `order` 重排。
- **`order` 的规则**：参数必须恰好等于“当前文件里存在的全部点名”集合各一次；先 `list` 看清现状再写。
- 点位坐标来自 `/plan` 终点（你点的那一下），**不需要把机器人开到那**，只要 RViz 能规划过去即可。
- 改完建议 `list` 复核，再起导览。

---

## 5. 导览（正式实跑）

前提：导航栈已起、已 `2D Pose Estimate` 定位、遥控器在手、机器人 FSM=801。

**推荐：后台运行（SSH 断开不中断）**

```bash
source ~/GuideBot/env.sh
cd ~/GuideBot/nav2_work
setsid nohup python3 scripts/tourtest12.py \
  --live --expected-fsm 801 \
  --max-forward .8 --turn-floor .8 \
  --route logs/lab_route_20261130.json \
  --relocalize apply --crowd apply \
  --retry-window 120 --retry-interval 3 --leg-restarts 5 \
  --auto-continue \
  </dev/null >logs/tourtest12.log 2>&1 &
```

**前台运行（调试用，能被 Ctrl-C 打断）**

```bash
source ~/GuideBot/env.sh
python3 scripts/tourtest12.py \
  --live --expected-fsm 801 \
  --max-forward .8 --turn-floor .8 \
  --route logs/lab_route_20261130.json \
  --relocalize apply --crowd apply \
  --retry-window 120 --retry-interval 3 --leg-restarts 5 \
  --auto-continue
```

参数说明：
- `--route` **绝不能省**：runner 默认是旧 5 点 `logs/tour_route.json`，会静默跑旧路线。
- `--expected-fsm 801`：机器人不在该状态就拒绝发速度。
- `--max-forward .8 --turn-floor .8`：速度包络与转身底盘下限（由内部 turn4 速度桥执行）。
- `--relocalize apply`：每段出发前做有界重定位（修正漂移）；`report` 只记录不重置。
- `--crowd apply`：到站后转向人群；无把握时朝录点朝向（`fallback_point`）。
- `--retry-*` / `--leg-restarts`：出发前与中途的自动重试。
- `--auto-continue`：到站讲解完自动去下一点（无人值守巡游）。
- `</dev/null >... 2>&1 &`：**nohup 后台必须加**，否则 SSH 断开/终端输入会拖死进程。

> 当前认可“非常好”的版本就是 `scripts/tourtest12.py`（md5 见文件清单）。它的行为等价于已验证的 `tourtest11.py`：**只有人群检测 ok 才转人群，否则朝录点朝向**。

---

## 6. 监控与工具

**导览状态**（另开终端，勿中断巡游）
```bash
cat logs/tour_status.json
python3 scripts/tour_ctl.py status
python3 scripts/tour_ctl.py next      # 仅在 stage==arrived（讲解完）时放行下一站
python3 scripts/tour_ctl.py stop      # 请求停止巡游
```

**硬急停 / 使能**
```bash
python3 scripts/bridge_enable.py disable   # 关速度桥（急停）
python3 scripts/bridge_enable.py enable
python3 scripts/bridge_enable.py status
```

**取消 RViz 里挂着的导航目标**
```bash
python3 scripts/cancel_preview_goals.py
```

**定位读数 / 手动重设初始位姿**
```bash
python3 scripts/read_amcl_pose.py                 # 打印 /amcl_pose 的 x,y,yaw
python3 scripts/set_initial_pose.py X Y YAW       # 发布 /initialpose
```

**手动清代价地图**（采点/调试用）
```bash
docker exec guidebot-nav-guard bash -c 'source /opt/ros/humble/setup.bash; \
  ros2 service call /global_costmap/clear_entirely_global_costmap std_srvs/srv/Empty'
docker exec guidebot-nav-guard bash -c 'source /opt/ros/humble/setup.bash; \
  ros2 service call /local_costmap/clear_entirely_local_costmap std_srvs/srv/Empty'
```
> 采点时常驻 `python3 scripts/clear_on_capture.py` 会自动做这件事。

**人群检测自检（静止，不发速度）**
```bash
docker exec guidebot-nav-guard bash -c 'source /opt/ros/humble/setup.bash; \
  python3 /work/scripts/crowd_heading2.py --once'
```
输出 JSON：`ok/heading/confidence/points/range_m/...`；`ok=false` 时会退回朝录点朝向。

**停止导航栈**
```bash
./run_guard_055_squeeze_07_turn.sh stop
```

---

## 7. 文件清单与 md5（当前实跑配置）

用 `md5sum` 核对；换文件前先对 md5。

| 文件 | 作用 | md5 |
|---|---|---|
| `scripts/tourtest12.py` | 主导览 runner（人机+worker 一体） | `71bc643fb0d7e87130505bc8bfa0aa01` |
| `scripts/crowd_heading2.py` | 人群方位检测 helper（到站转身用） | `03c097807f18a1d02384a730f8925df7` |
| `scripts/host_velocity_bridge_turn4.py` | 宿主速度桥（sport API 20Hz，--max-forward .8 --turn-floor .8） | `03d345828779abdb81089d3b76face9d` |
| `scripts/velocity_guard_turn4.py` | 容器内速度护栏（急停/防护、gait 下限 0.3） | `a36fd6f190e64c70cdd0297e0dc9e72a` |
| `scripts/nav2_speed04_guard_055_squeeze_07_turn.launch.py` | 07_turn 导航栈 launch | `129806b5b6a2a1c6c7076c8aed704683` |
| `scripts/route_points.py` | 采点/改点（new/record/list/delete/order） | `6aa48eee5180592d9451cdaafaa1b92a` |
| `scripts/clear_on_capture.py` | 录点自动清图 watchdog | `9017ddbbafd5c733c8cc0b65ea9125d9` |
| `scripts/capture_preview_goal.py` | 订阅 /plan 写 logs/selected_goal.json | `ef271487642696b96b82d061ca4f3e5b` |
| `maps/lab_20261130.pgm` | 当前地图图像 | `2a440413c0a13218010d0c231a4c2a25` |
| `maps/lab_20261130.yaml` | 当前地图描述 | `36a377c48bbf3ad4867e74e1d03bfa74` |
| `logs/lab_route_20261130.json` | 当前 6 点路线 | `ad5ce72e4b507f25613d25bdb070599c` |

其它配套（由上面入口自动调用，一般不用手敲）：
- `scripts/container_navigation_speed04_guard_055_squeeze_07_turn.sh`：容器内启动脚本（传感器桥、mapping_inputs、nav2_localization、maintain_motion_localization、导航栈、capture_preview_goal）。
- `scripts/nav2_localization.launch.py`：map_server + AMCL（`config/nav2_preview.yaml`）；实验版 `nav2_localization_amcl.launch.py` + `config/nav2_preview_amcl.yaml`。
- `mapping.sh`（宿主）+ `scripts/container_mapping.sh`（容器内）：建图入口。
- `scripts/host_sensor_bridge.py` / `scripts/container_sensor_bridge.py`：宿主↔容器传感器转发。
- `run_guard_055_squeeze_07_turn.sh`（宿主）+ `_amcl.sh`：导航栈入口（A/实验 B）。

---

## 8. 易错点（踩过的坑）

1. **`--route` 必须显式带** `logs/lab_route_20261130.json`：runner 默认是旧 5 点路线，漏了会静默跑错点位（白跑一次）。
2. **RViz 必须 `ssh -XC`** 登录，否则 `rviz` 子命令报 DISPLAY 错误。
3. **建图与导航栈互斥**：启动任何一个前先 `stop` 另一个（脚本会检测并存容器并拒绝启动）。
4. **SSH 一断栈就停**：导航栈放 tmux；导览用 `setsid nohup ... </dev/null &`；`< /dev/null` 和重定向到日志缺一不可。
5. **`</dev/null >log 2>&1 &` 不能省**：别的写法在断连后进程会被 SIGHUP 或卡在 stdin。
6. **地图名/点名只能 字母数字_ -**；`save` 同名拒绝覆盖，`new` 已存在拒绝创建。
7. **`record` 有时效**：`logs/selected_goal.json` 的 receipt 必须 ≤120 s 内，超时重录。
8. **`order` 必须列全**：调整顺序时现有全部点名各出现一次，缺/多都报错。
9. **实跑必须遥控器在手 + FSM=801**；不改机器人模式/FSM；速度桥急停用 `bridge_enable.py disable`。
10. **到站面向人群**：`crowd_heading2` 只认“未被地图记录的残差激光点”里最大的一簇，会把大物件/别人误当观众；无把握（`ok=false`）时按设计朝**录点朝向**，不要改回“猜 best_heading”的旧逻辑（那会让兜底失效、朝墙转）。

---

## 9. 日志与排错

### 9.1 日志在哪里

| 文件 | 内容 |
|---|---|
| `logs/tourtest12.log` | 导览主日志（上面导览命令重定向产生） |
| `logs/tour_status.json` | 当前 stage / 到站进度 / reloc / crowd 字段 |
| `logs/crowd_heading.log` + `logs/crowd_history.jsonl` | 每站人群估计与历史 |
| `logs/selected_goal.json` | 最近一次 `/plan` 捕获的终点（采点用） |
| `logs/capture_selected_goal.log` | 采点捕获进程日志 |
| `logs/bridge_rpc_*.jsonl` | 速度桥事件（healthy / input_loss / velocity_timeout / wrong_fsm / operator_disable …） |

```bash
tail -f logs/tourtest12.log          # 跟导览
cat logs/tour_status.json            # 看当前到第几站
tail -f logs/crowd_heading.log       # 看到站人群估计
```

### 9.2 栈与容器排错

```bash
docker ps | grep -E 'guidebot-(nav-guard|mapping)'     # 哪个容器在跑
docker logs --tail 80 guidebot-nav-guard               # 导航栈输出
# 容器内 ROS 查话题/服务（DOMAIN_ID=42 已继承）
docker exec guidebot-nav-guard bash -c 'source /opt/ros/humble/setup.bash; ros2 node list'
docker exec guidebot-nav-guard bash -c 'source /opt/ros/humble/setup.bash; ros2 topic list'
docker exec guidebot-nav-guard bash -c 'source /opt/ros/humble/setup.bash; ros2 service list | grep clear_entirely'
```

重定位独立诊断（不施加，只看当前 AMCL 漂移量，输出 JSON 的 gain/delta/inliers）：
```bash
docker exec guidebot-nav-guard bash -c 'source /opt/ros/humble/setup.bash; \
  python3 /work/scripts/station_relocalization.py --once --dry-run'
# 有可信先验时：--once --dry-run --prior X Y
```

### 9.3 中断与恢复 SOP

```bash
# 正常停止导览：前台 Ctrl-C；后台用
python3 scripts/tour_ctl.py stop
# 硬急停（速度桥立即停发）
python3 scripts/bridge_enable.py disable
# 取消仍挂着、正在规划的 RViz 目标
python3 scripts/cancel_preview_goals.py
# 定位丢失：RViz 里重新 2D Pose Estimate，或
python3 scripts/set_initial_pose.py X Y YAW   # 可选；仅定位丢失时恢复用，不在自动流程里
```
恢复导览前：机器人在原地**别动**、确认 FSM=801、遥控器在手，再重新起栈/定位/导览。

---

## 附：三个窗口一次跑完的最短流程

```bash
# 窗口①（tmux）
cd ~/GuideBot/nav2_work
source ~/GuideBot/env.sh
./run_guard_055_squeeze_07_turn.sh start lab_20261130

# 窗口②（另开：ssh -XC lxy@100.101.36.77；RViz 里 2D Pose Estimate 定位）
cd ~/GuideBot/nav2_work
./run_guard_055_squeeze_07_turn.sh rviz

# 窗口③
cd ~/GuideBot/nav2_work
source ~/GuideBot/env.sh
setsid nohup python3 scripts/tourtest12.py --live --expected-fsm 801 \
  --max-forward .8 --turn-floor .8 --route logs/lab_route_20261130.json \
  --relocalize apply --crowd apply --retry-window 120 --retry-interval 3 \
  --leg-restarts 5 --auto-continue </dev/null >logs/tourtest12.log 2>&1 &
```
