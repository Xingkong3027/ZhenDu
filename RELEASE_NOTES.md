## 简体中文

帧渡 **2.1.3** 缩短了多段任务的校验时间。每段继续执行原有的 `ffprobe` 检查，最多同时检查 4 段。全部通过后按原顺序发布，校验失败或取消时清理本任务的临时输出。

在 Ryzen 5 3500X 的 Windows 电脑上，用同一份 318 MiB MP4、同一个 FFmpeg 和相同的流复制参数，交替运行串行和并行版本各 5 次。以下为中位数。

| 任务 | 串行 → 并行总耗时 | 总耗时减少 | 仅校验耗时 |
| --- | ---: | ---: | ---: |
| 切 20 段 | 3.12 → 1.87 秒 | 40% | 2.21 → 0.98 秒 |
| 切 60 段 | 6.76 → 3.42 秒 | 49% | 6.13 → 2.61 秒 |

两种段数各抽验了一整批输出，串行版、并行版与直接运行 FFmpeg 的成品 SHA-256 一致。

下载 **`ZhenDu-2.1.3-windows-x64-portable.zip`**，完整解压后运行 `ZhenDu.exe`。便携版包含简体中文与 English。

## English

ZhenDu **2.1.3** reduces validation time for split jobs. It runs the same per-file `ffprobe` checks on up to four segments at a time. Outputs are published in order once all checks pass. Temporary outputs for the job are cleaned up if validation fails or the job is cancelled.

On a Windows PC with a Ryzen 5 3500X, sequential and parallel validation were tested in five alternating rounds using the same 318 MiB MP4, FFmpeg binary and stream-copy arguments. Times are medians.

| Job | Sequential → parallel total | Total time reduction | Validation only |
| --- | ---: | ---: | ---: |
| Split into 20 segments | 3.12 → 1.87 s | 40% | 2.21 → 0.98 s |
| Split into 60 segments | 6.76 → 3.42 s | 49% | 6.13 → 2.61 s |

For each segment count, SHA-256 hashes matched for one complete batch produced by all three paths: sequential validation, parallel validation and direct FFmpeg.

Download **`ZhenDu-2.1.3-windows-x64-portable.zip`**, extract the entire archive, and run `ZhenDu.exe`. The portable package includes English and Simplified Chinese.
