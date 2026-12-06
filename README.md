# 养蚕病害辅助检测与二维码日志系统

用于大学课程展示的 Python 命令行项目：记录蚕的状态与处理情况，并将完整历史日志生成二维码。项目支持调用 OpenAI 兼容接口进行文字或图片辅助判断，也可在不配置 API 的情况下进行本地模拟演示。

AI 功能依赖外部模型服务，不包含自行训练的病害识别模型。结果仅供课程演示和辅助参考，不能作为专业确诊。

仓库地址：[silkworm-disease-detection](https://github.com/gimia7487-oss/silkworm-disease-detection)。

## 功能与工作方式

- **程序 A**：AI 文字症状检测、AI 图片检测、模拟检测、添加“已除虫”记录、查看全部历史。
- **确认后写入**：AI 返回一项预设判断后，只有输入 `y` 才追加日志；取消或调用失败不写入。
- **保留历史**：每条记录包含运行电脑的本地时间，精确到秒；只追加，不覆盖已有日志。
- **程序 B**：每秒读取 `log.txt`，比较内容的 SHA-256；内容变化后生成包含全部历史的二维码。
- **失败重试**：二维码生成失败后，下次轮询继续尝试；成功且内容未变时不重复生成。

两个程序在独立终端中运行，通过共享文件通信：

```text
用户 → 程序 A → log.txt → 程序 B → output/silkworm_log_qrcode.png
          ↕
    OpenAI 兼容 AI 服务（可选）
```

更详细的流程见 [ARCHITECTURE.md](ARCHITECTURE.md)，课堂演示步骤见 [DEMO_TESTS.md](DEMO_TESTS.md)。

## 环境要求

- 推荐 **Python 3.13**，已有 Windows + Python 3.13 的离线测试验证。源码使用 Python 3.10 起支持的类型注解语法；其他版本和系统需自行验证。
- Git：用于克隆项目。
- 依赖：`qrcode[pil]`、Pillow、openai、python-dotenv，见 [requirements.txt](requirements.txt)。
- 首次安装依赖需要网络；安装完成后，模拟检测和二维码生成无需调用 AI。
- AI 检测另需有效的 API Key、模型名称和网络连接；图片检测要求模型支持视觉输入。

## 安装步骤

以下命令在终端执行。Windows 推荐 PowerShell。

### 1. 下载项目

```powershell
git clone https://github.com/gimia7487-oss/silkworm-disease-detection.git
cd silkworm-disease-detection
```

本地已有项目时，直接进入包含 `program_a.py`、`program_b.py` 和本 README 的目录即可。原开发目录名为 `silkworm_disease_system`，不影响运行。

### 2. 创建独立环境并安装依赖

Windows PowerShell：

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

后续直接使用虚拟环境的解释器，无需激活脚本。如果 `py` 不可用，请先安装 Python 3.13；若 `python --version` 已显示正确版本，也可以用 `python -m venv .venv` 创建环境。

macOS / Linux 对应命令（未在本项目中验证）：

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
```

### 3. 可选：配置 AI

只演示模拟检测时，可以跳过此步骤。

Windows 下仅在 `.env` 不存在时复制模板，保留已有配置：

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
```

使用文本编辑器修改本地 `.env`：

```dotenv
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=
OPENAI_MODEL=your_model_name
```

| 配置项 | 填写方法 |
|---|---|
| `OPENAI_API_KEY` | 自行填写服务提供方的真实密钥；模板值无法调用 |
| `OPENAI_BASE_URL` | OpenAI 兼容 API 的基础路径；留空使用 SDK 默认地址 |
| `OPENAI_MODEL` | 服务提供方实际提供的模型名称；图片检测需支持视觉 |

当前接口为 Chat Completions（`/v1/chat/completions`）。Base URL 应填写服务方的基础路径，例如包含 `/v1` 的地址，而非完整的 `/chat/completions` 地址。

程序仅从项目 `.env` 读取这三项配置。API Key 不应粘贴到源码、日志、截图或 GitHub；公开模板只保留占位值。

## 运行方法

### 1. 先启动程序 B

在项目根目录的第一个 PowerShell 终端运行：

```powershell
.\.venv\Scripts\python.exe program_b.py
```

程序每秒检查日志。新下载的项目没有个人日志，程序会自动创建空的 `log.txt`；空日志不生成二维码。

### 2. 再启动程序 A

另开一个 PowerShell 终端，进入同一个项目根目录后运行：

```powershell
.\.venv\Scripts\python.exe program_a.py
```

菜单如下：

```text
1. AI 文字症状检测
2. AI 图片检测
3. 模拟病害检测
4. 添加“已除虫”记录
5. 查看全部历史日志
6. 退出
```

macOS / Linux 将上述解释器路径替换为 `./.venv/bin/python`。

### 3. 无需 API 的演示流程

1. 在 A 中选择 `3`，输入“疑似僵病”。
2. B 显示日志更新，并保存 `output/silkworm_log_qrcode.png`。
3. 在 A 中选择 `4`，追加“已除虫”记录。
4. 选择 `5`，检查两条记录均保留；B 会再次更新二维码。
5. 打开 PNG，使用支持 UTF-8 文本的扫码工具查看完整历史。
6. A 输入 `6` 退出，B 按 `Ctrl+C` 停止；两个程序独立退出。

日志格式示例（时间仅用于说明；实际记录使用运行时的本地时间）：

```text
2026年01月01日10时00分00秒：检查的内容：疑似僵病；
2026年01月01日10时05分00秒：已除虫；
```

[examples/demo_log.txt](examples/demo_log.txt) 是人工编写的格式示例，供阅读参考；程序不会自动导入它，也不会用它覆盖个人历史。

### 4. 可选：体验 AI

配置完成后，选择 `1` 输入症状，或选择 `2` 输入自己有权使用的本地图片路径。图片路径可带空格、中文或外层引号；相对路径以当前终端目录为基准，建议使用绝对路径。

仅启动程序不会请求 AI。提交症状或图片时，内容会发送到你配置的服务，可能产生费用。图片先在本地转为 PNG；AI 返回后输入 `y` 才写日志，其他输入取消。请求超时为 30 秒，SDK 自动重试关闭。

## 测试方法

在项目根目录执行：

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -v
```

macOS / Linux：

```bash
./.venv/bin/python -B -m unittest discover -v
```

现有 14 项离线测试覆盖配置、AI 请求结构与异常、确认/取消、图片校验、日志追加、完整二维码载荷、容量溢出和监控失败重试。

测试使用 SDK 和配置替身，不读取真实 `.env`，不连接 AI 服务；测试日志、图片和二维码均写入临时目录。通过这些测试不代表模型真实识别准确率或所有手机的扫码兼容性已被验证。

目前 Pillow 的 `Image.getdata()` 在测试中可能产生弃用警告；不影响当前测试通过，后续需随依赖版本升级维护。

## 项目结构

GitHub 仓库根目录包含：

```text
silkworm-disease-detection/
├── .env.example                # 公开配置模板，不含真实密钥
├── .gitignore                  # 排除配置、缓存、日志和生成图片
├── README.md                   # 项目介绍与使用方法
├── ARCHITECTURE.md             # 架构与 Mermaid 流程图
├── DEMO_TESTS.md               # 课堂演示与测试用例
├── requirements.txt            # 安装依赖
├── program_a.py                # 检测与日志录入
├── program_b.py                # 日志监控与二维码更新
├── ai_service.py               # AI 配置、图片处理与兼容接口调用
├── log_manager.py              # 时间戳、日志追加与读取
├── qr_manager.py               # 完整日志二维码生成
├── test_ai_service.py          # AI 服务和确认流程离线测试
├── test_local_workflow.py      # 日志、二维码和监控离线测试
├── examples/
│   └── demo_log.txt            # 人工编写的示例日志
└── output/
    └── .gitkeep                # 保留输出目录的空文件
```

本机使用或运行时还可能存在 `.env`、`.venv/`、`__pycache__/`、`log.txt` 和 `output/*.png`，这些文件不纳入公开版本。原有 `test.png` 来源尚未说明，保留在开发电脑并排除上传；图片检测可以使用自己准备的图片。

## 常见问题与当前限制

| 现象 | 处理方法 |
|---|---|
| 找不到 Python 或模块 | 确认 Python 已安装，使用同一个 `.venv` 解释器安装依赖和启动程序 |
| 未配置 API Key 或模型 | 本地填写 `.env`，或先使用模拟功能 |
| AI 连接失败、超时 | 检查网络、服务地址与代理；不要关闭证书验证 |
| 认证失败或 HTTP 403、429、5xx | 检查密钥、权限、额度、限流和服务状态 |
| 图片请求失败 | 检查路径、文件、模型视觉能力和服务的接口格式 |
| AI 返回格式不符 | 当前只接受六项预设判断，其他输出不会写日志 |
| 二维码容量溢出 | 单个二维码容量有限；程序不截断历史，原二维码可能已经过期，应检查 B 的成功提示 |
| 手机无法识别中文 | 换用支持 UTF-8 文本的解码工具；PNG 生成成功不代表所有扫描器兼容 |

当前推荐单个 A 与单个 B 配合运行，未实现多写进程锁。二维码直接保存，磁盘写入故障时不保证原图完整；日志不受二维码生成失败影响。依赖清单尚未锁定版本，升级后应重新运行测试。
