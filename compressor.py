#!/usr/bin/env python3
"""
Agent 记忆压缩器 - 执行智能压缩
基于今天学的洞见：三层蒸馏机制（捕获→过滤→提炼）
"""

import os
import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Dict
import analyzer  # 导入分析器


class MemoryCompressor:
    """记忆压缩器：执行压缩操作"""

    def __init__(self, memory_dir: str = None, backup_dir: str = "memory-backup"):
        if memory_dir is None:
            # 自动定位到 workspace 的 memory 目录
            workspace = Path(__file__).resolve().parent.parent.parent
            self.memory_dir = workspace / "memory"
        else:
            self.memory_dir = Path(memory_dir).resolve()  # 转为绝对路径
        self.backup_dir = Path(backup_dir).resolve()
        self.backup_dir.mkdir(exist_ok=True)

    def _validate_filename(self, filename: str) -> Path:
        """验证文件名安全性，防止路径遍历攻击"""
        # 禁止路径组件
        if '/' in filename or '\\' in filename or '..' in filename:
            raise ValueError(f"非法文件名: {filename}")

        # 只允许 .md 文件
        if not filename.endswith('.md'):
            raise ValueError(f"仅支持 .md 文件: {filename}")

        return self.memory_dir / filename

    def create_backup(self, files_to_backup: List[str]) -> str:
        """创建备份"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_folder = self.backup_dir / f"backup_{timestamp}"
        backup_folder.mkdir(exist_ok=True)

        backed_up = []
        for filename in files_to_backup:
            src = self._validate_filename(filename)
            if src.exists():
                dst = backup_folder / filename
                shutil.copy2(src, dst)
                backed_up.append(filename)

        return str(backup_folder), backed_up

    def compress_to_case_format(self, content: str, original_filename: str) -> str:
        """将日记式记忆压缩为判例式"""
        # 已是判例式，直接返回
        if '情境' in content and '判断' in content and '后果' in content:
            return content

        # 尝试提取判例要素
        lines = content.split('\n')

        # 找第一条有意义的行作为情境
        context = ""
        for line in lines[:10]:
            if line.strip() and not line.startswith('#') and not line.startswith('-'):
                context = line.strip()
                break

        # 提取"执行结果"作为后果
        consequence = ""
        if '执行结果' in content:
            match = re.search(r'执行结果[^\n]*\n([^#]+)', content)
            if match:
                consequence = match.group(1).strip()[:200]

        # 提取"解决方案"作为修正
        fix = ""
        if '解决方案' in content:
            match = re.search(r'解决方案[^\n]*\n([^#]+)', content)
            if match:
                fix = match.group(1).strip()[:200]

        # 生成判例式格式
        return f"""【判例 #{original_filename.replace('.md', '')}】
- 情境：{context or '未知情境'}
- 判断：从经验中提取
- 后果：{consequence or '待记录'}
- 修正：{fix or '待完善'}
"""

    def compress_to_summary(self, content: str, original_filename: str) -> str:
        """提炼层：一句话总结应用场景"""
        # 提取第一个标题或第一句话
        title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if title_match:
            summary = title_match.group(1)
        else:
            lines = content.split('\n')
            for line in lines[:5]:
                if line.strip() and not line.startswith('#'):
                    summary = line.strip()[:100]
                    break
            else:
                summary = "待提炼"

        return f"## {summary}\n\n来源: {original_filename}\n\n（已压缩，详情见备份）"

    def compress_file(self, filename: str, mode: str = 'case') -> Dict[str, any]:
        """压缩单个文件"""
        file_path = self._validate_filename(filename)
        if not file_path.exists():
            return {'error': f"文件不存在: {filename}"}

        # 检查文件大小（50MB限制）
        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        if file_size_mb > 50:
            return {'error': f"文件过大 ({file_size_mb:.1f}MB)，跳过处理"}

        try:
            content = file_path.read_text(encoding='utf-8')
        except (PermissionError, UnicodeDecodeError, OSError) as e:
            return {'error': f"读取失败: {type(e).__name__}: {e}"}

        if mode == 'case':
            # 转换为判例式
            compressed = self.compress_to_case_format(content, filename)
        elif mode == 'summary':
            # 提炼为一句话
            compressed = self.compress_to_summary(content, filename)
        else:
            # 直接删除
            compressed = None

        return {
            'file': filename,
            'mode': mode,
            'original_size': len(content.encode('utf-8')),
            'compressed_size': len(compressed.encode('utf-8')) if compressed else 0,
            'reduction_ratio': 1.0 - (len(compressed.encode('utf-8')) / len(content.encode('utf-8'))) if compressed else 1.0,
            'compressed': compressed
        }

    def run(self, analysis_file: str = "memory-analysis-report.json", mode: str = 'case'):
        """运行压缩"""
        # 读取分析报告
        try:
            with open(analysis_file, 'r', encoding='utf-8') as f:
                analysis = json.load(f)
        except FileNotFoundError:
            return {'error': f"分析报告文件不存在: {analysis_file}"}
        except json.JSONDecodeError as e:
            return {'error': f"分析报告格式错误: {e}"}

        # 获取建议清理的文件
        files_to_compress = analysis['summary']['low_value_files'] + analysis['summary']['stale_files']
        files_to_compress = list(set(files_to_compress))  # 去重

        if not files_to_compress:
            return {'message': "没有需要压缩的文件"}

        print(f"🗜️  准备压缩 {len(files_to_compress)} 个文件...")

        # 创建备份
        backup_folder, backed_up = self.create_backup(files_to_compress)
        print(f"💾 备份已创建: {backup_folder}")

        # 执行压缩
        results = []
        for filename in files_to_compress:
            result = self.compress_file(filename, mode)
            if 'error' not in result:
                # 写入压缩内容
                if result['compressed']:
                    (self.memory_dir / filename).write_text(result['compressed'], encoding='utf-8')
                    print(f"✅ 已压缩: {filename} (节省 {result['reduction_ratio']*100:.1f}%)")
                else:
                    # 删除文件
                    (self.memory_dir / filename).unlink()
                    print(f"🗑️  已删除: {filename}")
                results.append(result)
            else:
                print(f"❌ 失败: {result['error']}")
                results.append(result)

        # 统计
        total_original = sum(r['original_size'] for r in results)
        total_compressed = sum(r['compressed_size'] for r in results)
        total_saved = total_original - total_compressed

        return {
            'backup_folder': backup_folder,
            'files_processed': len(results),
            'total_original_bytes': total_original,
            'total_compressed_bytes': total_compressed,
            'total_saved_bytes': total_saved,
            'reduction_ratio': total_saved / total_original if total_original > 0 else 0,
            'results': results
        }


if __name__ == "__main__":
    import sys

    mode = sys.argv[1] if len(sys.argv) > 1 else 'case'

    print(f"🚀 记忆压缩器启动 (模式: {mode})")
    print("=" * 50)

    compressor = MemoryCompressor()
    result = compressor.run(mode=mode)

    if 'error' in result:
        print(f"❌ 错误: {result['error']}")
    elif 'message' in result:
        print(f"✅ {result['message']}")
    else:
        print(f"\n📊 压缩统计:")
        print(f"  处理文件: {result['files_processed']}")
        print(f"  原始大小: {result['total_original_bytes'] / 1024:.1f} KB")
        print(f"  压缩后: {result['total_compressed_bytes'] / 1024:.1f} KB")
        print(f"  节省: {result['total_saved_bytes'] / 1024:.1f} KB ({result['reduction_ratio']*100:.1f}%)")
        print(f"  备份位置: {result['backup_folder']}")

        # 保存压缩报告
        output_file = "memory-compress-report.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n💾 报告已保存: {output_file}")
