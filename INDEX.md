# 正计时器项目 - 文件索引

## 快速导航

### 🚀 新手入门
1. **[README.md](README.md)** - 开始这里！功能介绍和基本使用方法
2. **[PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)** - 项目概览和快速开始指南

### 📦 源代码
- **[timer_counter.asm](timer_counter.asm)** - ⭐ 主汇编程序（推荐使用）
- **[timer.asm](timer.asm)** - 备选汇编程序
- **[hardware.inc](hardware.inc)** - 硬件常量和配置定义

### 🛠️ 构建和编译
- **[Makefile](Makefile)** - Make构建脚本（推荐）
- **[build.sh](build.sh)** - Shell构建脚本（自动检测编译器）

### 📚 文档
| 文件 | 目的 | 读者 |
|------|------|------|
| [README.md](README.md) | 功能和使用说明 | 所有用户 |
| [CONFIGURATION.md](CONFIGURATION.md) | 硬件配置定制 | 系统集成人员 |
| [TECHNICAL_DETAILS.md](TECHNICAL_DETAILS.md) | 技术实现深入讨论 | 开发者 |
| [TESTING.md](TESTING.md) | 测试方法和调试技巧 | QA和开发者 |
| [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) | 项目总体概览 | 项目经理 |
| [INDEX.md](INDEX.md) | 文件导航（本文件） | 所有人 |

### 🔧 项目配置
- **[.gitignore](.gitignore)** - Git忽略文件

### 📋 其他文件
- **[.env](.env)** - 环境配置（可选）
- **[Dockerfile](Dockerfile)** - Docker容器定义（可选）
- **[docker-compose.yml](docker-compose.yml)** - Docker编排（可选）
- **[requirements.txt](requirements.txt)** - Python依赖（可选）

## 按用途分类

### 如果您想...

#### 💻 编译程序
```bash
make                    # 使用默认NASM
make ASM=nasm build-nasm   # 显式使用NASM
make ASM=masm build-masm   # 使用MASM
./build.sh --auto      # 自动检测编译器
```
→ 参考 [Makefile](Makefile) 或 [build.sh](build.sh)

#### 🎯 了解功能
→ 从 [README.md](README.md) 开始，然后查看 [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)

#### 🔌 配置硬件
→ 查看 [CONFIGURATION.md](CONFIGURATION.md)
- 硬件端口地址
- 时钟频率
- 键盘矩阵
- 7段码定义

#### 🧠 学习实现细节
→ 研究 [TECHNICAL_DETAILS.md](TECHNICAL_DETAILS.md)
- 体系结构
- 数据结构
- 算法设计
- 中断处理

#### 🧪 测试程序
→ 遵循 [TESTING.md](TESTING.md)
- 单元测试
- 集成测试
- 性能测试
- 故障排除

#### 📝 修改代码
→ 编辑 [timer_counter.asm](timer_counter.asm)
- 参考 [hardware.inc](hardware.inc) 了解常量
- 参考 [TECHNICAL_DETAILS.md](TECHNICAL_DETAILS.md) 理解架构

## 文件大小统计

| 文件 | 大小 | 行数 | 类型 |
|------|------|------|------|
| timer_counter.asm | 18 KB | 739 | 源代码 |
| TECHNICAL_DETAILS.md | 14 KB | 500+ | 文档 |
| CONFIGURATION.md | 7.3 KB | 250+ | 文档 |
| TESTING.md | 7.7 KB | 280+ | 文档 |
| PROJECT_SUMMARY.md | 8.1 KB | 300+ | 文档 |
| README.md | 5.8 KB | 200+ | 文档 |
| hardware.inc | 8.1 KB | 300+ | 头文件 |
| Makefile | 3.5 KB | 130+ | 构建脚本 |
| build.sh | 6.8 KB | 250+ | 构建脚本 |
| **总计** | **~80 KB** | **~2800+** | **完整项目** |

## 代码结构

### timer_counter.asm 程序流程

```
DATASEG (数据段)
  ├─ display_buf      (显示缓冲区)
  ├─ time_buf         (当前时间)
  ├─ limit_buf        (限制时间)
  ├─ status_flag      (状态标志)
  ├─ input_buf        (输入缓冲)
  ├─ seg7_table       (7段码表)
  └─ key_map          (按键映射表)

CODESEG (代码段)
  ├─ MAIN             (主程序入口)
  ├─ INIT_8255        (8255初始化)
  ├─ INIT_8254        (8254定时器初始化)
  ├─ INIT_8259        (8259中断控制器初始化)
  ├─ MAIN_LOOP        (主循环)
  ├─ 输入处理
  │  ├─ SCAN_KEYBOARD_INPUT
  │  ├─ PROCESS_DIGIT_INPUT
  │  └─ ADD_INPUT_DONE
  ├─ 显示处理
  │  ├─ REFRESH_DISPLAY
  │  ├─ DISPLAY_TIME
  │  └─ CLEAR_DISPLAY
  ├─ 时间处理
  │  ├─ TIME_INCREMENT  (递增1秒)
  │  ├─ CHECK_LIMIT_REACHED
  │  └─ BLINK_AND_RESET
  ├─ 工具函数
  │  ├─ DIGIT_TO_7SEG
  │  └─ DELAY函数
  └─ IRQ6_HANDLER      (中断处理程序)
```

## 硬件连接

### 8255端口连接
```
PA0-PA3 (列输出)    ──→ 键盘列选
PA4-PA7 (行输入)    ←── 键盘行信号
PB0-PB7 (段码输出)  ──→ 数码管段码
PC0-PC3 (位选输出)  ──→ 数码管位选
```

### 8254连接
```
CLK输入  ← 晶体振荡器 (2MHz)
OUT0输出 → 8259中断请求 (IRQ6)
```

### 8259连接
```
IRQ6输入   ← 8254 OUT0
INT输出    → CPU中断引脚
D0-D7     ← 数据总线
A0        ← 地址线
```

## 编译输出

编译成功后会生成：

```
bin/
├── timer.com      (NASM编译的COM文件)
└── timer.exe      (MASM/TASM编译的EXE文件)

obj/
├── timer.obj      (目标文件)
└── timer.lst      (汇编列表文件)
```

## 关键编程点

### 时间数据结构
```
time_buf[4] = [MM_H, MM_L, SS_H, SS_L]
分钟高位 分钟低位 秒钟高位 秒钟低位
  0-9      0-9      0-5      0-9
```

### 状态标志位
```
bit 0: 运行 (1=运行, 0=停止)
bit 1: 暂停 (1=暂停, 0=继续)
bit 2: 输入 (1=输入, 0=计时)
bit 3: 闪烁 (1=闪烁, 0=正常)
```

### 7段码映射
数字 0-9 对应的7段码已在 `seg7_table` 中定义

## 常用命令

```bash
# 编译
make                    # 默认使用NASM
make ASM=nasm          # 显式指定NASM
make clean             # 清理编译输出

# 查看帮助
make help              # Makefile帮助
./build.sh -h          # build.sh帮助

# 检查编译工具
./build.sh -l          # 列出可用的汇编器
./build.sh -i          # 安装依赖
```

## 故障排除快速参考

| 问题 | 解决方案 | 参考文档 |
|------|---------|---------|
| 编译失败 | 检查汇编器安装 | [Makefile](Makefile) |
| 硬件不工作 | 检查端口地址 | [CONFIGURATION.md](CONFIGURATION.md) |
| 显示不亮 | 检查8255初始化 | [TESTING.md](TESTING.md) |
| 键盘无响应 | 增加扫描延迟 | [TESTING.md](TESTING.md) |
| 计时不准确 | 调整时钟频率 | [CONFIGURATION.md](CONFIGURATION.md) |

## 进阶主题

- [体系结构设计](TECHNICAL_DETAILS.md#体系结构概述)
- [中断处理流程](TECHNICAL_DETAILS.md#中断处理流程)
- [性能分析](TECHNICAL_DETAILS.md#性能分析)
- [硬件定制](CONFIGURATION.md)
- [高级测试](TESTING.md#高级测试)

## 扩展项目思路

1. **多个定时器** - 同时管理多个计时器
2. **报警功能** - 达到时间时发出声音
3. **显示更新** - 添加秒表显示或倒计时
4. **存储上限值** - 使用EEPROM保存常用限制
5. **LCD显示** - 升级到LCD显示屏

## 相关资源

- [x86汇编参考](http://ref.x86asm.net/)
- [NASM文档](https://www.nasm.us/doc/)
- [Intel 8086手册](https://en.wikipedia.org/wiki/Intel_8086)

## 许可证

- 类型: 教学/参考代码
- 使用: 可自由修改和扩展

## 联系方式

对于问题、建议或改进，请参考各文档中的相关部分。

---

**最后更新**: 2025-11-24  
**版本**: 1.0  
**状态**: ✓ 完成

**快速链接**:
- 🔴 [开始](README.md) → 📘 [总结](PROJECT_SUMMARY.md) → ⚙️ [配置](CONFIGURATION.md) → 🔬 [技术](TECHNICAL_DETAILS.md) → 🧪 [测试](TESTING.md)

