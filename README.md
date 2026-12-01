# G1 展厅导览（建图 / 采点 / 导览 全流程）

宇树 G1 EDU + Nav2 的展厅导览流水线：建图 → 采点/改点 → 导航栈 + 定位 → 到站面向人群的自动导览。
本文只含**当前实跑**用到的文件；完整命令/排错见 [PIPELINE_GUIDE.md](PIPELINE_GUIDE.md)，文件逐项说明见 [UPLOAD_MANIFEST.md](UPLOAD_MANIFEST.md)。

---

## 1. 前提（宿主机）

- 宇树 **G1 EDU**，已按宇树官方装好 `unitree_ros2`（`env.sh` 默认指向 `/home/unitree/unitree_ros2/cyclonedds_ws`，路径不同请改 `env.sh`）。
- 宿主 **ROS2 Foxy**（`/opt/ros/foxy`）+ `rmw_cyclonedds_cpp`。
- **Docker**（导航/建图跑在容器 `guidebot-nav2:humble` 里，用本仓库 `Dockerfile` 构建）。
- 网卡名默认 `eth0`（DDS 绑定）；不同请改 `env.sh` 里的 `CYCLONEDDS_URI`。
- 看 RViz 的电脑与机器人之间可 `ssh -X`。

## 2. 首次安装

把本仓库克隆/放置成 `~/GuideBot/nav2_work`（目录名随意，但**上一级要能放 `env.sh`**）：

```bash
cd ~/GuideBot/nav2_work
bash setup.sh          # 把 env.sh 放到上一级 + chmod +x；镜像不存在则自动 docker build
```

`setup.sh` 做的事：`cp env.sh ../env.sh`（脚本里用 `$ROOT/../env.sh` 引用）、给脚本加执行权限、缺失时 `docker build -t guidebot-nav2:humble .`。

> 也可以手动：`ln -sf "$PWD/env.sh" ../env.sh` + `docker build -t guidebot-nav2:humble .`

## 3. 起栈与定位（两个窗口）

```bash
# 窗口①（建议 tmux）：启动 07_turn 导航栈，参数是地图名（不带 .yaml）
cd ~/GuideBot/nav2_work
./run_guard_055_squeeze_07_turn.sh start lab_20261130

# 窗口②：ssh -XC 登录后打开 RViz，用 “2D Pose Estimate” 点出机器人真实位姿
./run_guard_055_squeeze_07_turn.sh rviz
```

停止：`./run_guard_055_squeeze_07_turn.sh stop`

## 4. 建图（换场地时）

建图与导航栈**互斥**，先停导航栈。

```bash
bash mapping.sh start          # slam_toolbox + 传感器桥
bash mapping.sh rviz           # ssh -XC；遥控走遍场地
bash mapping.sh save <地图名>  # 存 maps/<名>.yaml/.pgm（同名拒绝覆盖）
bash mapping.sh stop
```

## 5. 采点 / 改点

前提：导航栈已起、已定位。

```bash
R=logs/lab_route_20261130.json    # 现成 6 点路线；换场地用 new 新建

# 新建路线（仅第一次；--map 用 maps/ 下已有地图名）
python3 scripts/route_points.py new --map lab_20261130 --route $R

# 可选：录点时自动清代价地图
python3 scripts/clear_on_capture.py

# 每个点：RViz 用 “Nav2 Goal” 点出目标位置+朝向 → 出现 /plan → 立刻 record
python3 scripts/route_points.py record p1 --route $R
python3 scripts/route_points.py record p2 --route $R   # …p3..p6 同理

# 改位置=同名重录覆盖；增点=新名字 record（追加）；删点=delete；改序=order（须列全）
python3 scripts/route_points.py list   --route $R
python3 scripts/route_points.py delete p5 --route $R
python3 scripts/route_points.py order  p1 p2 p3 p4 p6 --route $R
```

## 6. 导览（正式实跑）

前提：栈已起、已定位、遥控器在手、机器人 FSM=801。**`--route` 不能省。**

```bash
source ~/GuideBot/env.sh
cd ~/GuideBot/nav2_work
setsid nohup python3 scripts/tourtest12.py \
  --live --expected-fsm 801 --max-forward .8 --turn-floor .8 \
  --route logs/lab_route_20261130.json \
  --relocalize apply --crowd apply \
  --retry-window 120 --retry-interval 3 --leg-restarts 5 \
  --auto-continue </dev/null >logs/tourtest12.log 2>&1 &
```

到站行为：人群检测有把握（`ok`）就转向人群，否则朝该点录制的朝向（`fallback_point`）。

## 7. 监控与工具

```bash
python3 scripts/tour_ctl.py status|next|stop
python3 scripts/bridge_enable.py enable|disable|status
python3 scripts/read_amcl_pose.py
python3 scripts/cancel_preview_goals.py
python3 scripts/set_initial_pose.py X Y YAW      # 定位丢失时手动重设（可选）
./run_guard_055_squeeze_07_turn.sh stop
```

更多日志位置、容器排错、重定位诊断见 [PIPELINE_GUIDE.md](PIPELINE_GUIDE.md) 第 9 节。

## 8. 安全须知

- 真机运动**必须**：遥控器在手、`--expected-fsm 801`、随时可 `bridge_enable.py disable` 急停。
- 不修改机器人运动模式/FSM；本仓库不自动切换运行模式。
- 建图与导航栈互斥；SSH 断开前用 `tmux`/`setsid nohup` 保活，否则栈会被停。
- 默认地图/路线为 `lab_20261130` / `logs/lab_route_20261130.json`；换地图后同步改命令里的图名与 `--route`。

## 9. 目录

```
mapping.sh                                  建图入口
run_guard_055_squeeze_07_turn.sh            导航栈入口
Dockerfile                                  镜像 guidebot-nav2:humble
env.sh                                      Foxy + Unitree DDS 环境
scripts/                                    建图/导航/采点/导览/工具脚本
config/                                     Nav2/AMCL/SLAM/RViz/行为树配置
maps/lab_20261130.{yaml,pgm}                当前地图
logs/lab_route_20261130.json                当前 6 点路线
```
