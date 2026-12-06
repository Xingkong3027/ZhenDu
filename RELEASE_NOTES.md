## 简体中文

帧渡 **2.1.2** 修复了低码率 MP4 在处理中长期显示 **48 B** 的问题。48 B 是初始文件头。现在单文件和分段输出都会及时写出已有的音视频数据，队列约每半秒读取实际大小。开始时可能短暂显示文件头大小，完成后显示最终文件大小。

下载 **`ZhenDu-2.1.2-windows-x64-portable.zip`**，完整解压后运行 `ZhenDu.exe`。便携包含简体中文与 English。

## English

ZhenDu **2.1.2** fixes low-bitrate MP4 jobs that stayed at **48 B** during processing. The 48 bytes are the initial file header. Single-file and split outputs now flush available audio and video data promptly. The queue reads actual file sizes about twice a second, and shows final file sizes on completion.

Download **`ZhenDu-2.1.2-windows-x64-portable.zip`**, extract the entire archive, and run `ZhenDu.exe`. The portable package includes English and Simplified Chinese.
