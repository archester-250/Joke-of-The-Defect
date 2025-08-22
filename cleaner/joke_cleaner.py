#!/usr/bin/env python3
"""
鸡煲笑话数据清洗器
用于从原始评论数据中清洗和筛选出符合条件的冷笑话
"""

import os
import re
import json
import argparse
import asyncio
from openai import AsyncOpenAI
from openai import APIStatusError


async def clean_jokes(input_file, output_file='cleaned_jokes.md', api_key=None, api_url=None, 
               min_score=6.0, model='deepseek-chat', batch_size=100, verbose=False):
    """
    异步清洗鸡煲笑话数据的主函数
    
    Args:
        input_file: 输入文件路径
        output_file: 输出文件路径
        api_key: OpenAI兼容API的密钥
        api_url: API接口URL
        min_score: 最低分数阈值
        model: 使用的模型
        batch_size: 每批处理的笑话数量
        verbose: 是否启用详细日志模式
    """
    import asyncio
    from openai import AsyncOpenAI
    
    # 检查输入文件类型
    if input_file.lower().endswith('.json'):
        print(f"从JSON报告文件 {input_file} 加载并筛选笑话")
        with open(input_file, 'r', encoding='utf-8') as f:
            report_data = json.load(f)
        cleaned_jokes = report_data.get('jokes', [])
        save_results(cleaned_jokes, output_file, min_score, verbose)
        print("从JSON筛选完成！")
        return
    
    # 获取API密钥和URL
    api_key = api_key or os.getenv('OPENAI_API_KEY')
    api_url = api_url or os.getenv('OPENAI_API_URL')

    if not api_key:
        raise ValueError("需要提供API密钥，请设置环境变量OPENAI_API_KEY或传入api_key参数")
    
    print(f"api_url: {api_url}")
    
    # 初始化异步OpenAI客户端
    client = AsyncOpenAI(
        api_key=api_key,
        base_url=api_url
    )
    
    # 加载笑话数据
    jokes = load_jokes_from_file(input_file)
    print(f"从文件加载了 {len(jokes)} 条笑话")
    
    # 清洗所有笑话
    cleaned_jokes = await process_all_jokes(jokes, client, model, batch_size, verbose)
    
    # 保存结果
    save_results(cleaned_jokes, output_file, min_score, verbose)
    
    print("数据清洗完成！")


def load_jokes_from_file(file_path):
    """
    从markdown文件加载笑话数据
    
    Args:
        file_path: 文件路径
        
    Returns:
        笑话项目列表
    """
    jokes = []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # 使用正则表达式提取编号和内容
    pattern = r'^(\d+)\.\s+(.+)$'
    
    for line in content.split('\n'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
            
        match = re.match(pattern, line)
        if match:
            joke_id = match.group(1)
            joke_content = match.group(2)
            jokes.append({
                'id': joke_id,
                'content': joke_content,
                'is_joke': False,
                'score': 0.0,
                'reason': ""
            })
            
    return jokes


async def process_all_jokes(jokes, client, model, batch_size, verbose):
    """
    异步处理所有笑话数据
    
    Args:
        jokes: 所有笑话列表
        client: OpenAI客户端
        model: 使用的模型
        batch_size: 每批处理的笑话数量
        verbose: 是否启用详细日志模式
        
    Returns:
        处理后的笑话列表
    """
    import asyncio
    
    total_batches = (len(jokes) + batch_size - 1) // batch_size
    cleaned_jokes = []
    
    print(f"开始数据清洗，共 {len(jokes)} 条笑话，分 {total_batches} 批处理")
    
    # 创建批次
    batches = []
    for i in range(0, len(jokes), batch_size):
        batch = jokes[i:i + batch_size]
        batches.append(batch)
    
    # 并发处理批次，限制并发数量
    semaphore = asyncio.Semaphore(3)  # 最多3个并发
    
    async def process_batch_with_semaphore(batch, batch_num):
        async with semaphore:
            try:
                result = await process_batch(batch, client, model, verbose)
                print(f"完成第 {batch_num}/{total_batches} 批")
                return result
            except Exception as e:
                print(f"第 {batch_num} 批处理失败: {e}")
                return batch  # 返回原始批次以避免数据丢失
    
    # 创建所有任务
    tasks = []
    for i, batch in enumerate(batches, 1):
        task = process_batch_with_semaphore(batch, i)
        tasks.append(task)
    
    # 并发执行所有任务
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # 收集结果
    for result in results:
        if isinstance(result, list):
            cleaned_jokes.extend(result)
        elif isinstance(result, Exception):
            print(f"批次处理异常: {result}")
    
    return cleaned_jokes


async def process_batch(jokes, client, model_name, verbose=False):
    """
    处理一批笑话数据
    
    Args:
        jokes: 笑话列表
        client: OpenAI客户端
        model: 使用的模型
        verbose: 是否启用详细日志模式
        
    Returns:
        处理后的笑话列表
    """
    if verbose:
        print(f'[VERBOSE] 开始处理批次，包含 {len(jokes)} 条笑话')
    
    # 创建提示词
    jokes_text = "\n".join([f'{joke["id"]}. {joke["content"]}' for joke in jokes])
    
    prompt = f'''你是一个专业的网络笑话筛选专家。请从以下关于"鸡煲"（杀戮尖塔故障机器人角色）的B站评论中，筛选出符合冷笑话标准的内容。

数据清洗标准：
1. 有明显笑点或幽默感
2. 包含谐音梗、改编梗、网络梗
3. 具有网络调侃属性（如"要考虑的就多了"这类梗）
4. 有创意的比喻、对比或讽刺
5. 模仿经典文学作品、影视台词等的改编

排除标准：
1. 纯粹的游戏状况描述（如"鸡煲又死了"）
2. 简单的情绪表达（如"鸡煲好强"）
3. 普通的观赏评论
4. 无意义的重复或表情包

评分说明：
- 10分：非常优秀的笑话，有很强的创意和笑点
- 7-9分：优秀的笑话，有明显笑点
- 5-6分：不错的笑话，有一定幽默感
- 3-4分：一般的笑话，笑点较弱
- 1-2分：不太算笑话，但有一些调侃成分
- 0分：不是笑话

待筛选内容：
{jokes_text}

请对每条内容进行评判，并按以下JSON格式返回结果：
{{
    "results": [
        {{
            "id": "笑话编号",
            "is_joke": true/false,
            "score": 评分(0-10),
            "reason": "筛选理由"
        }}
    ]
}}

只返回JSON格式的结果，不要其他内容。'''
    
    # 调用API
    max_retries = 1
    for attempt in range(max_retries):
        try:
            response = await client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=8192,
                response_format={"type": "json_object"}
            )
            
            # 解析响应
            try:
                result = json.loads(response.choices[0].message.content)
                results = result.get('results', [])
            except (json.JSONDecodeError, KeyError, IndexError, AttributeError) as e:
                print(f'解析API响应失败: {e}')
                print(f'响应内容: {response.choices[0].message.content}')
                return jokes
            
            # 更新笑话对象
            for res in results:
                joke_id = res.get('id')
                for joke in jokes:
                    if joke['id'] == joke_id:
                        joke['is_joke'] = res.get('is_joke', False)
                        joke['score'] = res.get('score', 0.0)
                        joke['reason'] = res.get('reason', '')
                        if verbose:
                            status = "✓" if joke['is_joke'] and joke['score'] >= 6.0 else "✗"
                            print(f'[VERBOSE] {status} {joke["id"]}: {joke["score"]:.1f}分 - {joke["reason"]}')
                        break
                        
            return jokes
            
        except APIStatusError as e:
            print(f"API调用失败 (尝试 {attempt + 1}/{max_retries})。")
            print(f"错误码: {e.status_code}")
            print(f"错误信息: {e.message}")
            try:
                error_details = e.response.json()
                print(f"详细错误: {json.dumps(error_details, indent=2, ensure_ascii=False)}")
            except (json.JSONDecodeError, AttributeError):
                print(f"原始响应: {e.response.text if e.response else '无'}")
            raise e
        except Exception as e:
            print(f"处理批次时发生未知错误: {type(e).__name__} - {e}")
            # 检查是否有response属性
            if hasattr(e, 'response') and e.response:
                try:
                    print(f"原始响应: {e.response.text}")
                except:
                    print("无法获取响应内容")
            raise e
    else:
        print("API调用在多次重试后仍然失败，跳过当前批次。")
        return jokes




def save_results(jokes, output_file, min_score=6.0, verbose=False):
    """
    保存清洗结果
    
    Args:
        jokes: 笑话列表
        output_file: 输出文件路径
        min_score: 最低分数阈值
        verbose: 是否启用详细日志模式
    """
    # 筛选合格的笑话
    qualified_jokes = [
        joke for joke in jokes 
        if joke['is_joke'] and joke['score'] >= min_score
    ]
    
    # 按分数排序
    qualified_jokes.sort(key=lambda x: x['score'], reverse=True)
    
    # 保存清洗后的笑话文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# 鸡煲笑话大全（数据清洗版）\n\n")
        
        for joke in qualified_jokes:
            f.write(f"{joke['id']}. {joke['content']}\n")
            
    print(f"保存了 {len(qualified_jokes)} 条合格笑话到 {output_file}")
    
    # 保存详细日志文件（包含所有笑话和前缀标记）
    if verbose:
        verbose_file = output_file.replace('.md', '_verbose.md')
        with open(verbose_file, 'w', encoding='utf-8') as f:
            f.write("# 鸡煲笑话数据清洗详细日志\n\n")
            f.write("**说明：**\n")
            f.write("- 【Y】表示被采纳的笑话\n")
            f.write("- 【N】表示被排除的内容\n")
            f.write("- 分数范围：0-10分，采纳阈值：{:.1f}分\n\n".format(min_score))
            
            # 按分数排序所有笑话
            all_jokes_sorted = sorted(jokes, key=lambda x: x['score'], reverse=True)
            
            for joke in all_jokes_sorted:
                # 决定是否被采纳
                is_accepted = joke['is_joke'] and joke['score'] >= min_score
                prefix = "【Y】" if is_accepted else "【N】"
                
                f.write(f"{prefix} **[{joke['score']:.1f}分]** {joke['id']}. {joke['content']}\n")
                f.write(f"   *原因：{joke['reason']}*\n\n")
                
        print(f"详细日志保存到 {verbose_file}")
    
    # 保存详细报告
    report_file = output_file.replace('.md', '_report.json')
    report_data = {
        'total_jokes': len(jokes),
        'qualified_jokes': len(qualified_jokes),
        'min_score': min_score,
        'acceptance_rate': f"{len(qualified_jokes)/len(jokes)*100:.1f}%",
        'verbose_mode': verbose,
        'jokes': [
            {
                'id': joke['id'],
                'content': joke['content'],
                'is_joke': joke['is_joke'],
                'score': joke['score'],
                'reason': joke['reason'],
                'accepted': joke['is_joke'] and joke['score'] >= min_score
            }
            for joke in jokes
        ]
    }
    
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, ensure_ascii=False, indent=2)
        
    print(f"详细报告保存到 {report_file}")
    print(f"采纳率：{len(qualified_jokes)}/{len(jokes)} ({len(qualified_jokes)/len(jokes)*100:.1f}%)")


async def main():
    """
    异步命令行入口函数
    """
    parser = argparse.ArgumentParser(description='清洗鸡煲笑话数据')
    parser.add_argument('input_file', help='输入文件路径')
    parser.add_argument('-o', '--output', default='cleaned_jokes.md', help='输出文件路径')
    parser.add_argument('--api-key', help='OpenAI API密钥')
    parser.add_argument('--api-url', help='API接口URL')
    parser.add_argument('--min-score', type=float, default=6.0, help='最低分数阈值')
    parser.add_argument('--model', default='deepseek-chat', help='使用的模型')
    parser.add_argument('--batch-size', type=int, default=100, help='每批处理的笑话数量')
    parser.add_argument('--verbose', action='store_true', help='启用详细日志模式')
    
    args = parser.parse_args()
    
    try:
        await clean_jokes(
            args.input_file, 
            args.output, 
            args.api_key, 
            args.api_url, 
            args.min_score, 
            args.model,
            args.batch_size,
            args.verbose
        )
    except KeyboardInterrupt:
        print("\n程序被用户中断")
        return 1
    except Exception as e:
        print(f"运行失败: {e}")
        return 1
        
    return 0


if __name__ == '__main__':
    import asyncio
    exit(asyncio.run(main()))