#!/usr/bin/env python3
"""
Agent 记忆压缩报告生成器
基于今天学的洞见：协作边界定义（清晰的角色和交付标准）
"""

import json
from datetime import datetime
from pathlib import Path


class Reporter:
    """报告生成器"""

    def __init__(self, analysis_file: str = "memory-analysis-report.json",
                 compress_file: str = "memory-compress-report.json"):
        self.analysis_file = Path(analysis_file)
        self.compress_file = Path(compress_file)

    def generate_markdown_report(self) -> str:
        """生成 Markdown 报告"""
        lines = []
        lines.append("# Agent 记忆压缩报告")
        lines.append(f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("\n---\n")

        # 读取分析报告
        if self.analysis_file.exists():
            with open(self.analysis_file, 'r', encoding='utf-8') as f:
                analysis = json.load(f)

            lines.append("## 📊 记忆分析结果")
            lines.append(f"\n| 指标 | 数量 |")
            lines.append(f"|------|------|")
            lines.append(f"| 总计 | {analysis['total']} |")
            lines.append(f"| 高价值 | {analysis['high_value']} |")
            lines.append(f"| 低价值 | {analysis['low_value']} |")
            lines.append(f"| 过期 (90天+) | {analysis['stale']} |")

            lines.append("\n### 🗑️ 建议清理的文件")
            low_value = analysis['summary']['low_value_files']
            stale = analysis['summary']['stale_files']
            all_to_clean = list(set(low_value + stale))

            for f in all_to_clean:
                lines.append(f"- {f}")

        lines.append("\n---\n")

        # 读取压缩报告
        if self.compress_file.exists():
            with open(self.compress_file, 'r', encoding='utf-8') as f:
                compress = json.load(f)

            lines.append("## 🗜️ 压缩执行结果")
            lines.append(f"\n| 指标 | 数值 |")
            lines.append(f"|------|------|")
            lines.append(f"| 处理文件 | {compress['files_processed']} |")
            lines.append(f"| 原始大小 | {compress['total_original_bytes'] / 1024:.1f} KB |")
            lines.append(f"| 压缩后 | {compress['total_compressed_bytes'] / 1024:.1f} KB |")
            lines.append(f"| 节省空间 | {compress['total_saved_bytes'] / 1024:.1f} KB |")
            lines.append(f"| 压缩率 | {compress['reduction_ratio']*100:.1f}% |")
            lines.append(f"| 备份位置 | `{compress['backup_folder']}` |")

            lines.append("\n### 📋 处理详情")
            for result in compress['results']:
                if 'error' not in result:
                    lines.append(f"- **{result['file']}**")
                    lines.append(f"  - 模式: {result['mode']}")
                    lines.append(f"  - 原始: {result['original_size']} bytes")
                    lines.append(f"  - 压缩后: {result['compressed_size']} bytes")
                    lines.append(f"  - 节省: {result['reduction_ratio']*100:.1f}%")

        lines.append("\n---\n")
        lines.append("## 💡 洞见应用")

        lines.append("\n基于今天学习的洞见：")
        lines.append("1. **删除90%记忆反而提升性能** — 主动清理低价值记忆")
        lines.append("2. **三层蒸馏机制** — 捕获→过滤→提炼")
        lines.append("3. **判例式记忆** — 情境+判断+后果+修正")
        lines.append("4. **协作边界定义** — 清晰的角色和交付标准")

        lines.append("\n### 下一步优化")
        lines.append("- [ ] 建立主动监控机制（达到阈值前触发存档）")
        lines.append("- [ ] 实现滚动窗口自动清理")
        lines.append("- [ ] 集成到 HEARTBEAT.md 定时任务")
        lines.append("- [ ] 开发 Web 可视化界面")

        return '\n'.join(lines)

    def save_report(self, output_file: str = "MEMORY_COMPRESSION_REPORT.md"):
        """保存报告"""
        report = self.generate_markdown_report()
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"✅ 报告已生成: {output_file}")
        return output_file


if __name__ == "__main__":
    print("📝 生成报告...")
    reporter = Reporter()
    report_file = reporter.save_report()
    print(f"\n📄 查看报告: cat {report_file}")
