<p align="center">
  <h1 align="center">🚨 IncidentPilot</h1>
  <p align="center">
    <strong>Lightweight AI-Powered Incident Investigation Engine CLI</strong><br>
    Zero dependencies · Multi-LLM backend · Multi-format reports
  </p>
  <p align="center">
    <a href="#-quick-start">Quick Start</a> ·
    <a href="#-core-features">Features</a> ·
    <a href="#-documentation">Docs</a> ·
    <a href="https://github.com/gitstq/IncidentPilot/releases">Releases</a>
  </p>
  <p align="center">
    <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
    <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
    <img src="https://img.shields.io/badge/Zero_Dependencies-✓-success.svg" alt="Zero Dependencies">
  </p>
</p>

---

> 🌐 **语言版本**: [简体中文](#简体中文) · [繁體中文](#繁體中文) · [English](#english)

---

<a id="简体中文"></a>

# 🎉 项目介绍

**IncidentPilot** 是一款轻量级的 AI 驱动运维事故调查引擎 CLI 工具，专为 SRE、DevOps 工程师和运维团队设计。

### 🔥 解决的核心痛点

- **告警疲劳**：每天收到大量告警，手动逐一排查效率极低
- **工具碎片化**：在 Prometheus、Grafana、日志系统、Runbook 之间反复切换
- **知识断层**：资深工程师的经验难以传承，新人处理事故效率低
- **事后复盘难**：事故调查过程缺乏标准化记录，复盘时信息缺失

### ✨ 自研差异化亮点

- **零外部依赖**：纯 Python 标准库实现，无需安装任何第三方包
- **多 LLM 后端**：支持 OpenAI、Anthropic Claude、Ollama（本地离线）、DeepSeek、通义千问
- **国产化支持**：内置飞书/钉钉通知渠道，支持国产 LLM（DeepSeek/通义千问）
- **离线模式**：通过 Ollama 实现完全本地化分析，数据不出企业
- **智能分类**：自动将告警分为 8 大类别（可用性/性能/错误率/安全/数据/网络/部署/依赖）
- **多格式报告**：支持 Markdown、JSON、HTML 三种报告格式

---

<a id="简体中文-特性"></a>

# ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🔍 **智能告警采集** | 自动从 Prometheus、日志系统、变更记录中采集事故上下文 |
| 🧠 **AI 根因分析** | 多 LLM 后端支持，智能分析事故根因并给出置信度评分 |
| 📊 **事故时间线** | 自动构建事故时间线，清晰展示事件发展脉络 |
| 📝 **多格式报告** | Markdown / JSON / HTML 三种格式，满足不同场景需求 |
| 🔔 **多渠道通知** | Slack / 飞书 / 钉钉 / Webhook / Email 全覆盖 |
| 📈 **历史模式分析** | 自动分析历史事故数据，识别重复模式和趋势 |
| 🔄 **YAML 工作流** | 通过 YAML 配置文件定义自动化调查流程 |
| 📋 **告警模板** | 内置 8 种常见告警模板，开箱即用 |
| 🏷️ **智能分类** | 自动将告警分为 8 大类别，精准匹配分析策略 |
| 🔒 **隐私优先** | 支持完全离线运行，数据不出企业网络 |

---

<a id="简体中文-快速开始"></a>

# 🚀 快速开始

## 环境要求

- **Python** 3.8 或更高版本
- **操作系统**：Linux / macOS / Windows
- **可选**：Ollama（本地 LLM）、Prometheus（指标采集）

## 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/IncidentPilot.git
cd IncidentPilot

# 安装（零依赖，直接使用）
pip install -e .
```

## 快速使用

```bash
# 1. 初始化配置
incidentpilot config init

# 2. 配置 LLM API Key（以 OpenAI 为例）
incidentpilot config set llm.openai.api_key sk-your-api-key-here

# 3. 使用内联告警进行调查
incidentpilot investigate --alert-text "High CPU usage on web-server-01" --severity critical

# 4. 使用告警文件进行调查
incidentpilot investigate --alert-file examples/sample_alert.json --output all

# 5. 使用 Ollama 本地 LLM（离线模式）
incidentpilot config set llm.default_backend ollama
incidentpilot investigate --alert-text "Memory usage exceeded 95%" --llm ollama

# 6. 使用 DeepSeek
incidentpilot config set llm.deepseek.api_key your-deepseek-key
incidentpilot investigate --alert-text "Database connection timeout" --llm deepseek

# 7. 使用通义千问
incidentpilot config set llm.qwen.api_key your-qwen-key
incidentpilot investigate --alert-text "Pod crash loop detected" --llm qwen
```

---

<a id="简体中文-使用指南"></a>

# 📖 详细使用指南

## 告警调查

```bash
# 完整调查（采集 + AI 分析 + 通知）
incidentpilot investigate -a alert.json -l openai -o all -d ./reports

# 仅采集上下文数据（不进行 AI 分析）
incidentpilot investigate -a alert.json --collect-only

# 调查时跳过通知
incidentpilot investigate -a alert.json --no-notify
```

## 历史记录与统计

```bash
# 查看最近 20 条调查记录
incidentpilot history -n 20

# 按严重级别筛选
incidentpilot history --severity critical

# 查看事故统计（最近 30 天）
incidentpilot stats --days 30

# 导出统计数据为 JSON
incidentpilot stats --format json
```

## 工作流自动化

```bash
# 预览工作流步骤
incidentpilot workflow examples/workflow_example.txt --dry-run

# 执行工作流
incidentpilot workflow examples/workflow_example.txt
```

## 通知管理

```bash
# 发送 Slack 通知
incidentpilot notify -c slack -m "Incident resolved" -t "All Clear" --severity low

# 发送飞书通知
incidentpilot notify -c feishu -m "需要关注：CPU 使用率异常" -t "告警通知"

# 发送钉钉通知
incidentpilot notify -c dingtalk -m "服务恢复通知" -t "恢复确认"
```

## 告警模板

```bash
# 列出所有内置模板
incidentpilot template list

# 查看特定模板
incidentpilot template show --name high_cpu
```

---

<a id="简体中文-设计思路"></a>

# 💡 设计思路与迭代规划

## 设计理念

1. **零依赖原则**：仅使用 Python 标准库，降低部署复杂度和安全风险
2. **离线优先**：支持 Ollama 本地 LLM，满足数据不出企业的安全要求
3. **渐进式增强**：从规则分析到 AI 分析，从手动操作到自动化工作流
4. **开放集成**：通过标准 API 和 Webhook 与现有运维工具链无缝集成

## 技术选型

| 组件 | 选择 | 原因 |
|------|------|------|
| 语言 | Python 3.8+ | 运维领域最主流的语言，标准库丰富 |
| HTTP 客户端 | urllib | 零依赖，标准库内置 |
| LLM 接口 | REST API | 统一接口，支持多后端切换 |
| 配置格式 | JSON | 标准库原生支持，无需 YAML 解析器 |
| 报告格式 | Markdown/HTML/JSON | 覆盖人类阅读和程序处理两种场景 |

## 后续迭代计划

- [ ] 🔄 支持 Grafana API 集成
- [ ] 📊 支持 Datadog/PagerDuty 告警接入
- [ ] 🏗️ Web Dashboard 可视化界面
- [ ] 🔗 支持 OpenTelemetry 链路追踪集成
- [ ] 📱 移动端通知推送
- [ ] 🤖 支持 AutoRFT 自动生成事后复盘报告
- [ ] 🔐 RBAC 权限管理
- [ ] 📦 Docker/K8s 部署方案

---

<a id="简体中文-打包部署"></a>

# 📦 打包与部署指南

## 作为 Python 包安装

```bash
pip install git+https://github.com/gitstq/IncidentPilot.git
```

## Docker 部署

```dockerfile
FROM python:3.11-slim
COPY . /app
WORKDIR /app
RUN pip install -e .
ENTRYPOINT ["incidentpilot"]
```

## CI/CD 集成

```yaml
# GitHub Actions 示例
- name: Investigate Incident
  run: |
    pip install -e .
    incidentpilot investigate -a alert.json -l openai -o all
```

---

<a id="简体中文-贡献指南"></a>

# 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

详细贡献指南请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。

---

<a id="简体中文-开源协议"></a>

# 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

<a id="繁體中文"></a>

# 🎉 專案介紹

**IncidentPilot** 是一款輕量級的 AI 驅動運維事故調查引擎 CLI 工具，專為 SRE、DevOps 工程師和運維團隊設計。

### 🔥 解決的核心痛點

- **告警疲勞**：每天收到大量告警，手動逐一排查效率極低
- **工具碎片化**：在 Prometheus、Grafana、日誌系統、Runbook 之間反覆切換
- **知識斷層**：資深工程師的經驗難以傳承，新人處理事故效率低
- **事後覆盤難**：事故調查過程缺乏標準化記錄，覆盤時資訊缺失

### ✨ 自研差異化亮點

- **零外部依賴**：純 Python 標準庫實現，無需安裝任何第三方套件
- **多 LLM 後端**：支援 OpenAI、Anthropic Claude、Ollama（本地離線）、DeepSeek、通義千問
- **國產化支援**：內建飛書/釘釘通知管道，支援國產 LLM（DeepSeek/通義千問）
- **離線模式**：透過 Ollama 實現完全本地化分析，資料不出企業
- **智慧分類**：自動將告警分為 8 大類別（可用性/效能/錯誤率/安全/資料/網路/部署/依賴）
- **多格式報告**：支援 Markdown、JSON、HTML 三種報告格式

---

<a id="繁體中文-特性"></a>

# ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🔍 **智慧告警採集** | 自動從 Prometheus、日誌系統、變更記錄中採集事故上下文 |
| 🧠 **AI 根因分析** | 多 LLM 後端支援，智慧分析事故根因並給出置信度評分 |
| 📊 **事故時間線** | 自動建構事故時間線，清晰展示事件發展脈絡 |
| 📝 **多格式報告** | Markdown / JSON / HTML 三種格式，滿足不同場景需求 |
| 🔔 **多管道通知** | Slack / 飛書 / 釘釘 / Webhook / Email 全覆蓋 |
| 📈 **歷史模式分析** | 自動分析歷史事故資料，識別重複模式和趨勢 |
| 🔄 **YAML 工作流** | 透過 YAML 設定檔定義自動化調查流程 |
| 📋 **告警範本** | 內建 8 種常見告警範本，開箱即用 |
| 🏷️ **智慧分類** | 自動將告警分為 8 大類別，精準匹配分析策略 |
| 🔒 **隱私優先** | 支援完全離線運行，資料不出企業網路 |

---

<a id="繁體中文-快速開始"></a>

# 🚀 快速開始

## 環境要求

- **Python** 3.8 或更高版本
- **作業系統**：Linux / macOS / Windows
- **可選**：Ollama（本地 LLM）、Prometheus（指標採集）

## 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/IncidentPilot.git
cd IncidentPilot

# 安裝（零依賴，直接使用）
pip install -e .
```

## 快速使用

```bash
# 1. 初始化設定
incidentpilot config init

# 2. 設定 LLM API Key（以 OpenAI 為例）
incidentpilot config set llm.openai.api_key sk-your-api-key-here

# 3. 使用內聯告警進行調查
incidentpilot investigate --alert-text "High CPU usage on web-server-01" --severity critical

# 4. 使用告警檔案進行調查
incidentpilot investigate --alert-file examples/sample_alert.json --output all

# 5. 使用 Ollama 本地 LLM（離線模式）
incidentpilot config set llm.default_backend ollama
incidentpilot investigate --alert-text "Memory usage exceeded 95%" --llm ollama
```

---

<a id="繁體中文-使用指南"></a>

# 📖 詳細使用指南

## 告警調查

```bash
# 完整調查（採集 + AI 分析 + 通知）
incidentpilot investigate -a alert.json -l openai -o all -d ./reports

# 僅採集上下文資料（不進行 AI 分析）
incidentpilot investigate -a alert.json --collect-only

# 調查時跳過通知
incidentpilot investigate -a alert.json --no-notify
```

## 歷史記錄與統計

```bash
# 查看最近 20 條調查記錄
incidentpilot history -n 20

# 按嚴重級別篩選
incidentpilot history --severity critical

# 查看事故統計（最近 30 天）
incidentpilot stats --days 30
```

## 工作流自動化

```bash
# 預覽工作流步驟
incidentpilot workflow examples/workflow_example.txt --dry-run

# 執行工作流
incidentpilot workflow examples/workflow_example.txt
```

---

<a id="繁體中文-設計思路"></a>

# 💡 設計思路與迭代規劃

## 設計理念

1. **零依賴原則**：僅使用 Python 標準庫，降低部署複雜度和安全風險
2. **離線優先**：支援 Ollama 本地 LLM，滿足資料不出企業的安全要求
3. **漸進式增強**：從規則分析到 AI 分析，從手動操作到自動化工作流
4. **開放整合**：透過標準 API 和 Webhook 與現有運維工具鏈無縫整合

## 後續迭代計劃

- [ ] 🔄 支援 Grafana API 整合
- [ ] 📊 支援 Datadog/PagerDuty 告警接入
- [ ] 🏗️ Web Dashboard 視覺化介面
- [ ] 🔗 支援 OpenTelemetry 鏈路追蹤整合
- [ ] 📱 行動端通知推送
- [ ] 🤖 支援 AutoRFT 自動生成事後覆盤報告

---

<a id="繁體中文-貢獻指南"></a>

# 🤝 貢獻指南

歡迎貢獻程式碼！請遵循以下步驟：

1. Fork 本倉庫
2. 建立特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交變更 (`git commit -m 'feat: add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 建立 Pull Request

---

<a id="繁體中文-開源協議"></a>

# 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

<a id="english"></a>

# 🎉 Introduction

**IncidentPilot** is a lightweight AI-powered incident investigation engine CLI tool designed for SRE, DevOps engineers, and operations teams.

### 🔥 Core Pain Points Solved

- **Alert Fatigue**: Receiving hundreds of alerts daily with inefficient manual triage
- **Tool Fragmentation**: Constantly switching between Prometheus, Grafana, logs, and runbooks
- **Knowledge Gap**: Senior engineer expertise is hard to transfer to new team members
- **Post-Incident Review**: Lack of standardized investigation records makes retrospectives difficult

### ✨ Key Differentiators

- **Zero Dependencies**: Built entirely with Python standard library — no third-party packages needed
- **Multi-LLM Backend**: Supports OpenAI, Anthropic Claude, Ollama (local/offline), DeepSeek, Qwen
- **China Ecosystem Support**: Built-in Feishu/DingTalk notifications, native Chinese LLM support
- **Offline Mode**: Fully local analysis via Ollama — data never leaves your network
- **Smart Classification**: Automatically categorizes alerts into 8 categories (availability, performance, error rate, security, data, network, deployment, dependency)
- **Multi-Format Reports**: Markdown, JSON, and HTML output formats

---

<a id="english-features"></a>

# ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🔍 **Smart Context Collection** | Auto-collects incident context from Prometheus, logs, and change records |
| 🧠 **AI Root Cause Analysis** | Multi-LLM backend support with confidence scoring |
| 📊 **Incident Timeline** | Auto-builds chronological timeline of incident events |
| 📝 **Multi-Format Reports** | Markdown / JSON / HTML for different consumption needs |
| 🔔 **Multi-Channel Notifications** | Slack / Feishu / DingTalk / Webhook / Email |
| 📈 **Historical Pattern Analysis** | Identifies recurring patterns and trends from past incidents |
| 🔄 **YAML Workflows** | Define automated investigation pipelines via YAML config |
| 📋 **Alert Templates** | 8 built-in templates for common alert types |
| 🏷️ **Smart Classification** | Auto-classifies alerts into 8 categories with tailored analysis |
| 🔒 **Privacy First** | Supports fully offline operation — data never leaves your network |

---

<a id="english-quick-start"></a>

# 🚀 Quick Start

## Requirements

- **Python** 3.8+
- **OS**: Linux / macOS / Windows
- **Optional**: Ollama (local LLM), Prometheus (metrics collection)

## Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/IncidentPilot.git
cd IncidentPilot

# Install (zero dependencies)
pip install -e .
```

## Quick Usage

```bash
# 1. Initialize configuration
incidentpilot config init

# 2. Configure LLM API Key (OpenAI example)
incidentpilot config set llm.openai.api_key sk-your-api-key-here

# 3. Investigate with inline alert
incidentpilot investigate --alert-text "High CPU usage on web-server-01" --severity critical

# 4. Investigate with alert file
incidentpilot investigate --alert-file examples/sample_alert.json --output all

# 5. Use Ollama local LLM (offline mode)
incidentpilot config set llm.default_backend ollama
incidentpilot investigate --alert-text "Memory usage exceeded 95%" --llm ollama

# 6. Use DeepSeek
incidentpilot config set llm.deepseek.api_key your-deepseek-key
incidentpilot investigate --alert-text "Database connection timeout" --llm deepseek

# 7. Use Qwen (Alibaba Cloud)
incidentpilot config set llm.qwen.api_key your-qwen-key
incidentpilot investigate --alert-text "Pod crash loop detected" --llm qwen
```

---

<a id="english-usage-guide"></a>

# 📖 Detailed Usage Guide

## Incident Investigation

```bash
# Full investigation (collect + AI analysis + notify)
incidentpilot investigate -a alert.json -l openai -o all -d ./reports

# Collect context only (skip AI analysis)
incidentpilot investigate -a alert.json --collect-only

# Skip notifications
incidentpilot investigate -a alert.json --no-notify
```

## History & Statistics

```bash
# View recent 20 investigation records
incidentpilot history -n 20

# Filter by severity
incidentpilot history --severity critical

# View incident statistics (last 30 days)
incidentpilot stats --days 30

# Export statistics as JSON
incidentpilot stats --format json
```

## Workflow Automation

```bash
# Preview workflow steps
incidentpilot workflow examples/workflow_example.txt --dry-run

# Execute workflow
incidentpilot workflow examples/workflow_example.txt
```

## Notifications

```bash
# Send Slack notification
incidentpilot notify -c slack -m "Incident resolved" -t "All Clear" --severity low

# Send Feishu notification
incidentpilot notify -c feishu -m "需要关注：CPU 使用率异常" -t "告警通知"

# Send DingTalk notification
incidentpilot notify -c dingtalk -m "Service recovered" -t "Recovery Confirmed"
```

## Alert Templates

```bash
# List all built-in templates
incidentpilot template list

# View specific template
incidentpilot template show --name high_cpu
```

---

<a id="english-design"></a>

# 💡 Design Philosophy & Roadmap

## Design Principles

1. **Zero Dependencies**: Python standard library only — reduces deployment complexity and attack surface
2. **Offline First**: Ollama support ensures data never leaves your network
3. **Progressive Enhancement**: From rule-based analysis to AI-powered, from manual to automated workflows
4. **Open Integration**: Standard APIs and webhooks for seamless integration with existing toolchains

## Tech Stack

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Language | Python 3.8+ | Most popular in ops, rich standard library |
| HTTP Client | urllib | Zero dependencies, built-in |
| LLM Interface | REST API | Unified interface, multi-backend support |
| Config Format | JSON | Native standard library support |
| Report Formats | Markdown/HTML/JSON | Covers both human and machine consumption |

## Roadmap

- [ ] 🔄 Grafana API integration
- [ ] 📊 Datadog/PagerDuty alert ingestion
- [ ] 🏗️ Web Dashboard UI
- [ ] 🔗 OpenTelemetry trace integration
- [ ] 📱 Mobile push notifications
- [ ] 🤖 Auto-generated post-incident review reports
- [ ] 🔐 RBAC permission management
- [ ] 📦 Docker/K8s deployment solution

---

<a id="english-packaging"></a>

# 📦 Packaging & Deployment

## Install as Python Package

```bash
pip install git+https://github.com/gitstq/IncidentPilot.git
```

## Docker Deployment

```dockerfile
FROM python:3.11-slim
COPY . /app
WORKDIR /app
RUN pip install -e .
ENTRYPOINT ["incidentpilot"]
```

## CI/CD Integration

```yaml
# GitHub Actions example
- name: Investigate Incident
  run: |
    pip install -e .
    incidentpilot investigate -a alert.json -l openai -o all
```

---

<a id="english-contributing"></a>

# 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Create a Pull Request

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

---

<a id="english-license"></a>

# 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
