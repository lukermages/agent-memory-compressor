#!/usr/bin/env python3
"""
Agent 记忆分析器 - 识别低价值记忆
基于今天学的洞见：删除90%记忆反而提升性能
"""

import os
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Tuple


class MemoryAnalyzer:
    """记忆分析器：扫描并分类记忆价值"""

    def __init__(self, memory_dir: str = None):
        if memory_dir is None:
            # 自动定位到 workspace 的 memory 目录
            # __file__ 是 projects/agent-memory-compressor/analyzer.py
            # parent.parent.parent 是 workspace
            workspace = Path(__file__).resolve().parent.parent.parent
            self.memory_dir = workspace / "memory"
        else:
            self.memory_dir = Path(memory_dir)
        self.three_months_ago = datetime.now() - timedelta(days=90)

    def scan_memory_files(self) -> List[Path]:
        """扫描所有记忆文件"""
        files = []
        print(f"📂 检查目录: {self.memory_dir}")
        print(f"   目录存在: {self.memory_dir.exists()}")
        if self.memory_dir.exists():
            all_files = list(self.memory_dir.glob("*"))
            print(f"   所有文件: {len(all_files)} 个")
            for f in self.memory_dir.glob("*.md"):
                files.append(f)
        return sorted(files, reverse=True)  # 新到旧

    def extract_timestamp(self, content: str) -> datetime:
        """从内容中提取时间戳"""
        # 匹配格式: ## 检查点 2026-03-20 22:02
        match = re.search(r'## (检查点|更新|\[.*\])\s+(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})', content)
        if match:
            date_str = match.group(2)
            time_str = match.group(3)
            try:
                return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            except (ValueError, AttributeError):
                pass

        # 回退到文件修改时间
        return datetime.now()  # 默认当前时间

    def extract_tags(self, content: str) -> List[str]:
        """提取标签"""
        tags = []
        # 匹配 [标签] 格式
        tag_matches = re.findall(r'\[([^\]]+)\]', content[:500])  # 只看前500字符
        return tag_matches

    def calculate_value_score(self, content: str, timestamp: datetime) -> Dict[str, float]:
        """计算记忆价值评分"""
        score = 0.0
        factors = {}

        # 因素1：时效性（越近越好）
        days_old = (datetime.now() - timestamp).days
        time_score = max(0, 1 - days_old / 90)  # 3个月线性衰减
        score += time_score * 0.3
        factors['时效性'] = time_score

        # 因素2：结构化程度（判例式 > 日记式）
        has_structure = all(keyword in content for keyword in ['情境', '判断', '后果', '修正'])
        structure_score = 1.0 if has_structure else 0.5
        score += structure_score * 0.4
        factors['结构化'] = structure_score

        # 因素3：洞见密度（"洞见"、"精髓"、"核心"关键词出现次数）
        insights = len(re.findall(r'(洞见|精髓|核心|关键)', content))
        insight_score = min(1.0, insights / 3)  # 3个及以上为满分
        score += insight_score * 0.2
        factors['洞见密度'] = insight_score

        # 因素4：长度（精炼优于冗长）
        length_score = 1.0 if len(content) < 1000 else 0.6
        score += length_score * 0.1
        factors['精炼度'] = length_score

        return {
            'total': score,
            'factors': factors
        }

    def analyze_file(self, file: Path) -> Dict[str, any]:
        """分析单个记忆文件"""
        try:
            content = file.read_text(encoding='utf-8')
        except:
            return {'error': f"无法读取 {file.name}"}

        timestamp = self.extract_timestamp(content)
        value_score = self.calculate_value_score(content, timestamp)
        tags = self.extract_tags(content)

        return {
            'file': file.name,
            'timestamp': timestamp.isoformat(),
            'days_old': (datetime.now() - timestamp).days,
            'tags': tags,
            'value_score': value_score,
            'size_bytes': len(content.encode('utf-8'))
        }

    def run(self) -> Dict[str, any]:
        """运行完整分析"""
        print("🔍 扫描记忆文件...")
        files = self.scan_memory_files()
        print(f"✅ 找到 {len(files)} 个记忆文件")

        results = []
        for f in files:
            result = self.analyze_file(f)
            if 'error' not in result:
                results.append(result)

        # 分类（生产值）
        high_value = [r for r in results if r['value_score']['total'] > 0.8]
        low_value = [r for r in results if r['value_score']['total'] < 0.6]
        stale = [r for r in results if r['days_old'] > 90]  # 90天未触及

        return {
            'total': len(results),
            'high_value': len(high_value),
            'low_value': len(low_value),
            'stale': len(stale),
            'details': results,
            'summary': {
                'high_value_files': [r['file'] for r in high_value],
                'low_value_files': [r['file'] for r in low_value],
                'stale_files': [r['file'] for r in stale]
            }
        }


if __name__ == "__main__":
    analyzer = MemoryAnalyzer()
    analysis = analyzer.run()

    print(f"\n📊 分析结果:")
    print(f"  总计: {analysis['total']} 条")
    print(f"  高价值: {analysis['high_value']} 条")
    print(f"  低价值: {analysis['low_value']} 条")
    print(f"  过期: {analysis['stale']} 条")

    print(f"\n🗑️ 建议清理的文件 (低价值 + 过期):")
    for f in analysis['summary']['low_value_files'] + analysis['summary']['stale_files']:
        print(f"  - {f}")

    # 保存分析报告
    output_file = "memory-analysis-report.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)
    print(f"\n💾 报告已保存: {output_file}")
