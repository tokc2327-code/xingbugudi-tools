# 星布谷地工具 · 云果烹饪助手

Windows 桌面工具，通过屏幕图像识别和键鼠操作制作和煦花果茶、时鱼汤。每次 5 份。

## 分享前先确认

- **画面尺寸**　游戏客户区（不含标题栏和边框）必须正好是 **2560 × 1600 像素**。建议使用这个尺寸的无边框游戏画面。仅调整桌面分辨率不一定有效。1920 × 1080、2560 × 1440 和其他尺寸目前不支持。
- **系统和界面**　已验证环境为 Windows 11 x64。使用简体中文游戏，窗口标题须为「星布谷地」。保留默认游戏界面布局，系统需有微软雅黑常规和粗体。没有指定显卡、CPU 或内存门槛，其他系统及游戏版本未验证。
- **权限**　启动器调用 Windows PowerShell 请求管理员权限。只运行可信来源的文件。解压到自己有写入权限的目录，助手会在此保存面板记录。
- **运行时**　游戏须在前台、画面完整无遮挡。不要移动窗口或同时使用鼠标。助手会尝试切回游戏，若未成功请在 20 秒内手动切回。运行中切走游戏会停，F9 可取消等待或停止。
- **使用前**　先确认游戏是否允许自动化操作。识别依赖画面，更新、遮挡或混合材料可能导致判断错误。首次建议只试 1 次，会实际消耗材料。

## 快速开始

1. 完整解压 ZIP。安装 Windows 用户版 Python 3.13 x64，使用默认用户安装目录，保留 Tcl/Tk 和 pip。启动器固定使用以下路径，其他版本或自定义路径不会被自动识别。
2. 在 PowerShell 执行以下命令，确保依赖装到启动器使用的 Python 中。第一行用于安装，第二行用于检查，成功会打印版本号。

~~~powershell
& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m pip install Pillow
& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -c "import tkinter, PIL; from PIL import ImageFont; [ImageFont.truetype(f,16) for f in ('msyh.ttc','msyhbd.ttc')]; print(PIL.__version__)"
~~~

3. 打开游戏菜谱，双击「启动.cmd」。选菜谱、填次数、点开始。花茶用两槽灰底花，时鱼汤请提前放好两槽灰底鱼，每槽 5/5。详见 [使用说明](使用说明.md)。

## 分享与检查

这是源码包，不含 Python、Pillow 或游戏。分享时使用干净的发布压缩包，避免转发本机烹饪记录、实测截图或 .git 目录。接收者无需 GitHub 令牌。

本机使用 Python 3.13.15、Pillow 13.0.0。可在解压目录执行 python test_panel.py 和 python test_tea.py 做模拟检查，不消耗材料。
