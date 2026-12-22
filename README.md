# 民宿/门店 AI 管家

以青来民宿·百子湾为例，把一台松果 CAM 放在前台公共区域。客人可以直接询问入住时间、投屏和周边餐饮，也可以点屏幕查看常见问题。没有资料、涉及订房付款或需要人工时，引导联系管家。

![前台界面示意，右侧为演示码](assets/screens/Home.png)

> 本仓库是家庭演示版。知识库为虚构资料，演示码无法添加真实管家。照片默认只在内存预览。板子重启后从系统首页手动打开应用。详见[自检记录](CHECKS.md)。

## 能做什么

| 场景 | 行为与限制 |
|---|---|
| 主动迎宾 | 点「迎宾挂机」，板载 NPU 用 YOLO11s Pose 检测人体并播放本地欢迎语，随后自动接通 MiniCPM-o 5。无身份识别或跨时段访客追踪。 |
| 知识库问答 | 前台调用 qinglai_lookup 查询 13 个主题。英文提问要求用英文回答。触屏「常见问题」提供其中 12 个入口，紧急情况另由提示词和工具处理。 |
| 扫码转人工 | 让客人自行扫码加管家微信，不会自动发送消息。价格仅供参考，付款、预订、退款转人工。真实码须由运营方另行提供。 |
| 咨询日报 | 每次有效查询按主题和北京时间小时累计，给出前十主题和咨询高峰。统计的是查询次数，不是人数或经过前台的客流。 |
| 打卡明信片 | 对话停止后，在场人员同意才拍照。倒计时 3 秒可取消，A 版竖图 1200 × 1600，随机短句、日期和邮戳。预览 15 秒，默认不保存。 |

[触屏问答](assets/screens/FAQ.png) · [示例日报](assets/screens/Report.png) · [明信片预览](assets/screens/Postcard-preview.png) · [A 版成片](assets/samples/Qinglai-A.png)

## USB 供电与迎宾挂机

接好持续供电的 USB 电源，保持 Wi-Fi 联网。确认现场明示、参与者同意后，从系统首页进入「青来管家」，点右上角「迎宾挂机」。无需再点「开始对话」。点「停止挂机」释放设备后可查日报、试音或拍照。「返回」和 Func 退出。设备重启或退出应用后需手动重新开启。

- 以画面为准调机位。人物框中心在横向 20% 至 80%，框高至少占 42%，置信度至少 0.33，停留约 1 秒才触发。在 [src/watch.py](src/watch.py) 的 Gate 中调整。依赖板载 /root/models/yolo11s_pose.mud。
- 同一批人只播一次「民宿管家小青，欢迎光临，有什么需要帮您的吗？」。停留时放宽检测范围减少抖动，连续 12 秒未检出才结束会话。两次问候至少相隔 45 秒，冷却期内新来客仍能接通问答。语音为本机 Microsoft Huihui Desktop 离线合成的演示素材，公开分发前核实授权或换成自有语音。
- 无人待机仅做本地检测。欢迎语结束后启动 MAP，看到「已连接」再提问，连接前的话不会缓存。应用通过本机内存套接字传帧，音视频不写文件。摄像头异常会重试。网络中断或会话退出时，有人则延时重连，最长退避 60 秒。断线期间请洽前台。
- 挂机不设两分钟本地会话上限，但平台断开、额度、供电和网络仍会影响问答。挂机时避免背景里持续有人，否则可能长时间使用额度。自动模式只修改内存中的 Harness 副本，保留手动模式和板上原配置。

## 硬件、模型与数据流

- **松果 CAM（PineaCAM）** 采用 Sipeed MaixCAM2、AX630C、摄像头、双麦克风、扬声器、Wi-Fi 和 2.4 英寸触屏。界面按 640 × 480 逻辑分辨率设计。
- **MiniCPM-o 5** 经 CPM Harness（板上 O5 Harness）和 MAP 扫码绑定凭证调用。前台实时模型为 minicpm-o5-realtime，协议版本 5，mode 为 omni，omniMode 为 video。实时音视频处理依赖外网和 MAP 额度。
- **MiniCPM-V** 是平台可用的独立视觉模型，本项目当前没有单独调用它。挂机检测由本地 YOLO11s Pose 处理，视频问答由 MiniCPM-o 5 处理，明信片用 Pillow 本地排版，日报不调用模型。
- **本地工具** 只监听 127.0.0.1:8000。前台向 /lookup 发出 JSON POST，例如 {"topic":"hours"}，服务返回文本并累计主题。触屏复用同一查询函数。无后台委派、第三方搜索或身份数据库。

## 文件与版本

本仓库取自板子当前运行目录。保留板端原始 app.yaml 的 1.3.0 元数据，系统首页缓存显示的 1.0.0 也可能滞后。实际功能以本仓库源码和自检结果为准。没有打包官方 OTA 程序、运行日志、真实绑定凭证或历史备份。

| 路径 | 用途 |
|---|---|
| [src/](src/) | 首页入口、语音、界面、知识库服务、日报、拍照、排版、配置和测试 |
| [knowledge/kb.jsonc](knowledge/kb.jsonc) | 首行注明虚拟测试数据。编辑时保留首行和主题名，以下部分为严格 JSON |
| [knowledge/prompt.txt](knowledge/prompt.txt) | 人设、迎宾语和转人工规则 |
| [config.example.json](config.example.json) | 从板端 /root/o5_config.json 导出的脱敏参考配置 |
| [assets/](assets/) | 板端插画、图标、演示码、字体与许可、样图及界面预览 |
| [tools/pack.py](tools/pack.py) | 将仓库结构还原成板端所需的同目录布局，不改业务源码 |
| [tools/selfcheck.py](tools/selfcheck.py) | 在临时目录组装并运行模拟测试，不连接 MAP 或摄像头 |

## 在已安装的设备上运行

1. 按 Func 回到首页，点「青来管家」。点「常见问题 → 入住退房」，应看到 15:00 起入住、12:00 前退房。
2. 点「试音」。确认已明示录音录像并获得现场同意后，点「开始对话」。应用自行以临时服务启动无界面 Harness，最长两分钟。不要再同时打开官方图形版 Harness，也不要另起 service.py。
3. 等待「已连接」，走近并问「几点退房？」。观察查询次数和实际语音回复。「已连接」本身不能证明已答题。
4. 点「停止对话」，再点「咨询日报」或「拍明信片」。拍照前请大家站在画面中央，确认同意后点拍摄。主页面点「返回」或短按 Func 退出。手动模式空闲三分钟退出，开启挂机后取消该计时。
5. 断网时可查看本地联系卡和常见问题。捕获到连接拒绝或连接失败时显示「请查网络」，其他错误可能显示「连接中断」。没有云端离线语音替代。

## 在新板部署

以下只适用于空白安装。已有项目请先备份，避免覆盖个人配置。仓库目录不能直接作为板端应用运行，必须先打包。

### 1. 联网、绑定与环境

在板上进入「设置 → WiFi」，连接可访问互联网的网络。在「设置 → 设备信息」查看 IP。登录 [MAP 平台](https://platform.modelbest.cn/)，在设置里选择绑定松果 CAM，按任一预装模型应用的屏幕提示扫码。确认有实时模型使用权限和额度。

在电脑 PowerShell 中进入仓库根目录，执行

~~~powershell
$board = Read-Host "输入板子 IP"
ssh "root@$board"
~~~

进入板子后核对版本和目录。最后一行用于退出 SSH。

~~~sh
cat /boot/ver
python3 /maixapp/modelbest/boot.py status
ls /maixapp/modelbest/current/apps/map_omni_cam2/{config.example.json,o5-harness-rs}
command -v systemd-run systemctl findmnt pidof aplay
python3 -B -c "import PIL, numpy, importlib.util; assert importlib.util.find_spec('maix')"
ls /maixapp/share/font/SourceHanSansCN-Regular.otf
exit
~~~

参考环境为松果 CAM 官方应用套件 1.1.12、Python 3.13.2、MaixPy 4.12.6。还需要 systemd、可执行的 /run 内存盘和随套件提供的音视频辅助程序。缺少 Harness 时按[官方上手文档](https://github.com/TheNight-Watch/pineacam-docs/blob/main/docs/01-上手.md)核对更新，勿手改 OTA 目录。

### 2. 打包与上传

电脑上用 Python 3.10 或以上版本。打包只用标准库。可选自检需要 Pillow 和 NumPy，在已有 Python 环境中安装后运行 python -B tools/selfcheck.py。测试使用虚拟数据和回环服务。

~~~powershell
python -B tools/pack.py
scp -O dist/qinglai.tar.gz "root@${board}:/root/qinglai.tar.gz"
ssh "root@$board"
~~~

打包工具按清单写入 29 个文件，去掉知识库首行说明后生成 kb.json。样图、测试报告和参考配置不会被塞进运行目录。未来替换真实资料后，部署包按私密资料保管。

### 3. 创建官方配置并登记应用

回到板子首页，退出 Harness。下面命令只用于获得机主授权的新板，发现已有安装、现有配置或进程时停止。不要在已装好的演示板重复执行。

~~~sh
(
  set -eu
  umask 077
  for path in /root/qinglai /root/o5_config.json /maixapp/apps/qinglai; do
    if test -e "$path"; then echo "已存在，请先备份 $path"; exit 1; fi
  done
  if pidof o5-harness-rs; then echo "请先退出 Harness"; exit 1; fi
  mkdir -m 700 /root/qinglai
  tar -xzf /root/qinglai.tar.gz -C /root/qinglai
  cd /root/qinglai/concierge
  python3 -B verify.py
  python3 -B check_ui.py
  python3 -B verify_print.py
  python3 -B configure.py
  mkdir -m 755 /maixapp/apps/qinglai
  install -m 644 app.yaml icon.png main.py /maixapp/apps/qinglai/
  cd /maixapp/apps
  umask 022
  python3 gen_app_info.py
)
~~~

configure.py 按[官方说明](https://github.com/TheNight-Watch/pineacam-docs/blob/main/docs/03-CPM-Harness.md)先把设备自带的完整 config.example.json 复制到 /root/o5_config.json，再写入 foreground.taskPrompt 和 tools.custom.http。已有配置会拒绝覆盖。不要拿仓库示例直接替换不同版本的系统配置。安装完成按上文「在已安装的设备上运行」启动。

### 4. 凭证和可编辑资料

- 所有 API Key 字段均使用空字符串占位。扫码绑定时保持为空，不填任何占位文字。当前应用检查前台 Key 必须为空。若未来自行调用 MAP API，由独立程序从环境变量读取个人 Key，本仓库无需设置它。不要把个人 Key、设备签名凭证或原始配置提交到仓库。
- 板上修改 /root/qinglai/concierge/kb.json 的已有主题值，下一次查询自动读取。修改知识库结构或 prompt.txt 不会自动改写已生效的配置，需退出 Harness、备份后重新核对工具参数和提示词。
- 运营方可单独把带静区的真实微信码放到板上 /root/qinglai/concierge/wechat.png 后重开。真实码不入库，另备可读联系方式。示例二维码只含演示文字。
- 需要排查端口时运行 ss -lntp | grep :8000。check.py 会发起真实查询并影响正在运行的日报，只在隔离测试服务上使用。

## 隐私和边界

仅部署在前台等公共区域，不进客房，不做人脸身份识别。拍摄范围外要提前明示录音录像、云端处理、用途和人工替代方式。对话开启时音视频会发往 MAP。业务服务不保留原始对话，不能据此推断云端留存期限。设备本身与云端的日志政策须在上线前复核。

咨询统计只保存固定主题计数和 24 个小时分桶，未识别主题归为转人工。默认在 /run/qinglai-reports/counts.json 保留当日和上一统计日，重启清空。应用运行跨北京时间零点时结算，关闭后在下一次启动补结算。无后台常驻日报任务。小样本汇总也应限制访问。

明信片默认 allow_save=false，照片只在内存预览，不走云端。正式启用前需制定访问、保留和删除规则。只有显式启用并由本人再次点同意保存，才写入 /root/qinglai-postcards/ 下的随机文件名 PNG。当前不提供云端上传和自动清理。

## 素材和后续规划

[A 版展示图](assets/samples/Qinglai-A.png)使用 [Annie Spratt 的室内摄影](https://unsplash.com/photos/cozy-living-room-with-loft-and-large-window-ac5ksdFJa0U)，按 [Unsplash License](https://unsplash.com/license) 使用，非实际客房照片。[板端测试图](assets/samples/board-test.png)以纯色合成输入生成。标题为 Noto Serif SC，正文为 Source Han Sans CN，随附重命名的字形子集及 [SIL OFL 许可](assets/fonts/)。运行时不需下载字体。

后续计划包括经同意后生成限时、可撤销的云端扫码取图链接，以及小程序内的攻略、人工服务和明信片领取。这些功能尚未上线。
