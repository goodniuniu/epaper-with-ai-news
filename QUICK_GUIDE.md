# AI News E-paper Display - 快速使用指南

## 🚀 快速切换显示内容

### 显示AI新闻（每1分钟自动更新）
```bash
./scripts/switch_display.sh ai-news
```

### 显示天气/诗词
```bash
./scripts/switch_display.sh weather
```

### 停止所有显示
```bash
./scripts/switch_display.sh stop
```

### 查看当前状态
```bash
./scripts/switch_display.sh status
```

## 📰 当前AI新闻源

✅ **已启用**:
- **Wired AI** - 科技媒体AI专题 (5篇文章)
- **OpenAI Blog** - OpenAI官方博客 (4篇文章)
- **TechCrunch AI** - AI创业公司新闻 (3篇文章)

⚪ **可选启用**:
- Google AI Blog, DeepMind Blog, Anthropic Blog, NVIDIA AI Blog

## 📊 显示配置

- **更新频率**: 每1分钟
- **显示文章**: 最多10篇（实际根据屏幕空间显示）
- **字体大小**: 标题20px, 正文16px, 元数据10px
- **布局**: 优化显示更多内容

## 🔧 手动操作

### 测试配置
```bash
python3 src/main.py --test
```

### 控制台查看新闻
```bash
python3 src/main.py --console
```

### 生成调试图片
```bash
python3 src/main.py --dry-run --debug
```

### 手动显示一次
```bash
./scripts/run-once.sh
```

## ⚙️ 修改配置

编辑 `config.yml` 文件:
- 启用/禁用RSS源
- 调整更新间隔
- 修改显示文章数量
- 更改字体大小

## 🔄 自动服务安装

安装AI新闻自动服务:
```bash
./scripts/install.sh
```

服务说明:
- **ai-news-epaper.timer**: 每1分钟触发更新
- **ai-news-epaper.service**: 执行更新任务

## 📱 电子墨水屏显示内容

当前显示格式:
```
AI NEWS           # 标题
2025-11-19 09:53  # 时间

1. [OpenAI Blog] 新闻标题...
   — OpenAI Blog

2. [TechCrunch AI] 新闻标题...
   — TechCrunch AI

...更多文章...

Updated: 09:53 | 6 articles | 3 sources  # 底部状态
```

## 🆘 故障排除

### 显示问题
1. 检查服务状态: `./scripts/switch_display.sh status`
2. 查看日志: `tail -f /tmp/ai-news-epaper.log`
3. 手动测试: `python3 src/main.py`

### RSS源问题
1. 测试RSS源: `python3 src/main.py --test`
2. 检查网络连接
3. 更新RSS URL配置

### 硬件问题
1. 确保只有一个服务在运行
2. 检查电子墨水屏连接
3. 重启设备

## 📞 常用命令速查

```bash
# 快速切换
./scripts/switch_display.sh ai-news    # AI新闻
./scripts/switch_display.sh weather    # 天气诗词
./scripts/switch_display.sh stop       # 停止所有
./scripts/switch_display.sh status     # 查看状态

# 手动更新AI新闻
python3 src/main.py

# 查看最新新闻内容
python3 src/main.py --console

# 调试模式
python3 src/main.py --dry-run --debug
```