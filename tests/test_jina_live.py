"""
Jina 引擎实时功能测试 - 验证实际爬取能力
"""

import asyncio
import httpx
from agent_crawler.crawler.jina import JinaCrawler
from agent_crawler.crawler.base import CrawlerError


async def test_jina_live_fetch():
    """测试 Jina 引擎实际爬取网页"""
    print("\n" + "="*60)
    print("Jina 引擎实时功能测试")
    print("="*60)
    
    crawler = JinaCrawler()
    
    # 测试 1: 爬取简单网页
    print("\n[测试 1] 爬取 httpbin.org...")
    try:
        result = await crawler.fetch("https://httpbin.org/html")
        print(f"  ✅ 成功!")
        print(f"     标题: {result.title[:50] if result.title else 'N/A'}")
        print(f"     内容长度: {len(result.content)} 字符")
        print(f"     字数: {result.word_count}")
        print(f"     引擎: {result.engine_used}")
        print(f"     成功状态: {result.success}")
    except Exception as e:
        print(f"  ❌ 失败: {e}")
    
    # 测试 2: 爬取 GitHub 页面
    print("\n[测试 2] 爬取 GitHub 页面...")
    try:
        result = await crawler.fetch("https://github.com")
        print(f"  ✅ 成功!")
        print(f"     标题: {result.title[:50] if result.title else 'N/A'}")
        print(f"     内容长度: {len(result.content)} 字符")
        print(f"     字数: {result.word_count}")
        print(f"     引擎: {result.engine_used}")
    except CrawlerError as e:
        print(f"  ⚠️  CrawlerError: {e}")
        print(f"     is_blocked: {e.is_blocked}")
        print(f"     is_retryable: {e.is_retryable}")
    except Exception as e:
        print(f"  ❌ 失败: {e}")
    
    # 测试 3: 爬取 Wikipedia 页面
    print("\n[测试 3] 爬取 Wikipedia 页面...")
    try:
        result = await crawler.fetch("https://en.wikipedia.org/wiki/Python_(programming_language)")
        print(f"  ✅ 成功!")
        print(f"     标题: {result.title[:50] if result.title else 'N/A'}")
        print(f"     内容长度: {len(result.content)} 字符")
        print(f"     字数: {result.word_count}")
        print(f"     引擎: {result.engine_used}")
    except CrawlerError as e:
        print(f"  ⚠️  CrawlerError: {e}")
        print(f"     is_blocked: {e.is_blocked}")
        print(f"     is_retryable: {e.is_retryable}")
    except Exception as e:
        print(f"  ❌ 失败: {e}")
    
    # 测试 4: 错误处理 - 无效 URL
    print("\n[测试 4] 错误处理 - 无效 URL...")
    try:
        result = await crawler.fetch("not-a-valid-url")
        print(f"  ⚠️  未抛出错误，返回结果: {result}")
    except CrawlerError as e:
        print(f"  ✅ CrawlerError 正确抛出!")
        print(f"     消息: {str(e)[:100]}")
        print(f"     is_blocked: {e.is_blocked}")
        print(f"     is_retryable: {e.is_retryable}")
    except Exception as e:
        print(f"  ⚠️  其他异常: {type(e).__name__}: {e}")
    
    # 关闭连接
    await crawler.close()
    
    print("\n" + "="*60)
    print("Jina 引擎测试完成")
    print("="*60)


async def test_jina_response_parser():
    """测试 Jina 响应解析器"""
    print("\n" + "="*60)
    print("Jina 响应解析器测试")
    print("="*60)
    
    crawler = JinaCrawler()
    
    test_cases = [
        ("标准格式", """Title: Test Article
URL Source: https://example.com
Published Time: 2024-01-01
Markdown Content:
This is the content."""),
        
        ("带警告", """Title: Article with Warning
URL Source: https://example.com
Warning: This is a warning
Markdown Content:
Content here."""),
        
        ("无空行", """Title: No Empty Lines
URL Source: https://example.com
Published Time: 2024-01-01
Markdown Content:
Simple content."""),
    ]
    
    for name, response_text in test_cases:
        print(f"\n[测试] {name}")
        try:
            parsed = crawler._parse_jina_response(response_text)
            print(f"  ✅ 解析成功")
            print(f"     标题: {parsed.get('title', 'N/A')}")
            print(f"     URL: {parsed.get('url_source', 'N/A')[:50]}")
            print(f"     内容长度: {len(parsed.get('content', ''))} 字符")
        except Exception as e:
            print(f"  ❌ 解析失败: {e}")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    asyncio.run(test_jina_response_parser())
    asyncio.run(test_jina_live_fetch())
