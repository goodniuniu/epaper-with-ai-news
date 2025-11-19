# AI新闻手动控制脚本使用指南

## 📋 脚本概览

本项目提供了三个便捷的脚本来手动控制AI新闻电子墨水屏显示：

### 🎯 快速切换脚本 (推荐)

**文件**: `scripts/quick_next.py`

**功能**: 快速切换到下一篇文章，最简单直接的使用方式

```bash
# 切换到下一篇文章
python3 scripts/quick_next.py

# 或者直接执行（已添加可执行权限）
./scripts/quick_next.py
```

**输出示例**:
```
✅ 切换成功 - 第2/5页
```

### 📊 状态查看脚本

**文件**: `scripts/status.py`

**功能**: 显示当前系统状态，包括文章数量、网络状态、缓存情况等

```bash
# 查看系统状态
python3 scripts/status.py

# 或者直接执行
./scripts/status.py
```

**输出示例**:
```
📊 AI新闻显示状态
========================================
📖 当前页面: 第2/5页
📰 可用文章: 38篇
📄 当前显示: 1篇
🔄 分页模式: 启用
⏰ 下次切换: 8分钟后
🌐 网络状态: 在线
💾 缓存文章: 8篇
🕐 缓存状态: 新鲜
📅 最后更新: 11-19 11:52
🎯 显示模式: 单篇文章模式
========================================
```

### 🔧 详细导航脚本

**文件**: `scripts/next_article.py`

**功能**: 提供详细的导航信息和文章预览

```bash
# 详细导航到下一篇文章
python3 scripts/next_article.py

# 或者直接执行
./scripts/next_article.py
```

**输出示例**:
```
📰 AI News - Manual Article Navigation
==================================================
🔧 Initializing AI News Display...
📊 Current Status:
   Articles available: 38
   Current page: 2/5
   Pagination enabled: True
🌐 Network: online
💾 Cache: 8 articles cached

🔄 Attempting to cycle to next article...
✅ Successfully cycled to page 2/5
📖 Now displaying: 谷歌Gemini 3把GPT-5.1打成计量单位！...
📍 Source: 量子位 AI
🖥️  Updating e-paper display...
🎉 Display updated successfully!
```

## 🚀 使用场景

### 1. 快速浏览新闻
```bash
# 查看当前状态
./scripts/status.py

# 切换到下一篇文章
./scripts/quick_next.py

# 再次查看状态确认切换
./scripts/status.py
```

### 2. 网络故障时使用
当网络连接有问题时，脚本会自动使用缓存内容：

```bash
# 即使离线也能切换缓存的文章
./scripts/quick_next.py
```

### 3. 演示和调试
```bash
# 使用详细脚本查看完整信息
./scripts/next_article.py
```

## ⚙️ 工作原理

1. **智能检测**: 脚本自动检测网络状态和缓存情况
2. **无缝切换**: 在线时获取新内容，离线时使用缓存
3. **即时显示**: 切换后立即更新电子墨水屏显示
4. **状态保持**: 分页状态会持久保存，重启后继续

## 🔧 故障排除

### 问题1: 无法切换文章
```bash
# 检查状态
./scripts/status.py

# 如果显示只有1页，说明需要先运行更新
python3 src/main.py --dry-run --summaries
```

### 问题2: 显示网络错误
```bash
# 检查网络状态
./scripts/status.py

# 如果离线，系统会自动使用缓存
# 如果有缓存，仍然可以正常切换文章
```

### 问题3: 权限错误
```bash
# 添加可执行权限
chmod +x scripts/*.py
```

## 📱 建议使用方式

1. **日常使用**: 主要使用 `quick_next.py` 进行快速切换
2. **状态检查**: 使用 `status.py` 了解当前情况
3. **详细查看**: 需要详细信息时使用 `next_article.py`

## 🎉 享受您的AI新闻阅读体验！

这些脚本让您可以完全控制电子墨水屏的内容显示，无论是手动浏览还是系统自动更新，都能获得最佳的阅读体验。