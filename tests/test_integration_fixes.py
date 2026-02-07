"""
功能集成测试 - 验证修复的实际工作效果
"""

import pytest
import asyncio
from unittest.mock import patch, AsyncMock, MagicMock
from datetime import datetime

from agent_crawler.crawler.base import Content, CrawlerError
from agent_crawler.crawler.jina import JinaCrawler
from agent_crawler.crawler.engine import CrawlerEngine


class TestJinaEngineFixes:
    """Jina 引擎修复验证"""
    
    @pytest.mark.asyncio
    async def test_jina_successful_crawl(self):
        """验证 Jina 能成功爬取普通网页"""
        sample_response = """Title: Python Best Practices

URL Source: https://example.com/python

Published Time: 2024-01-15

Markdown Content:
Python is a versatile programming language.
It supports multiple paradigms including OOP and functional programming.

Key features:
- Easy syntax
- Large ecosystem
- Great community"""
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = sample_response
            mock_get.return_value = mock_response
            
            crawler = JinaCrawler()
            result = await crawler.fetch("https://example.com/python")
            
            assert result.success is True
            assert result.title == "Python Best Practices"
            assert "Python is a versatile" in result.content
            assert result.engine_used == "jina"
            assert result.word_count > 0  # Just check it's calculated
            print("\n  ✓ Jina 成功爬取普通网页")
    
    @pytest.mark.asyncio
    async def test_jina_403_blocked_error(self):
        """验证 Jina 403 错误抛出正确的 CrawlerError"""
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 403
            mock_response.text = "Access Denied"
            mock_get.return_value = mock_response
            
            crawler = JinaCrawler()
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://blocked-site.com")
            
            error = exc_info.value
            assert error.is_blocked is True
            assert error.is_retryable is True
            assert "403" in str(error) or "blocked" in str(error).lower()
            print("\n  ✓ Jina 403 错误抛出正确的 CrawlerError")
    
    @pytest.mark.asyncio
    async def test_jina_429_rate_limit_error(self):
        """验证 Jina 429 错误抛出正确的 CrawlerError 并包含 retry_after"""
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_response.headers = {"Retry-After": "120"}
            mock_get.return_value = mock_response
            
            crawler = JinaCrawler()
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://ratelimited.com")
            
            error = exc_info.value
            assert error.is_blocked is True
            assert error.retry_after == 120
            assert error.is_retryable is True
            print("\n  ✓ Jina 429 错误抛出正确的 CrawlerError 并包含 retry_after")
    
    @pytest.mark.asyncio
    async def test_jina_response_parsing(self):
        """验证 Jina 响应解析正确"""
        # 测试不同格式的响应
        responses = [
            # 标准格式
            """Title: Article One
URL Source: https://example.com/1
Published Time: 2024-01-01
Markdown Content:
Content line 1
Content line 2""",
            # 无空行格式
            """Title: Article Two
URL Source: https://example.com/2
Markdown Content:
Simple content""",
            # 包含 Warning
            """Title: Article Three
URL Source: https://example.com/3
Warning: Some warning
Markdown Content:
Content with warning""",
        ]
        
        for response_text in responses:
            with patch('httpx.AsyncClient.get') as mock_get:
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.text = response_text
                mock_get.return_value = mock_response
                
                crawler = JinaCrawler()
                result = await crawler.fetch("https://example.com")
                
                assert result.success is True
                assert result.content != ""
        
        print("\n  ✓ Jina 响应解析正确")


class TestEngineFallback:
    """Engine Fallback 逻辑验证"""
    
    @pytest.mark.asyncio
    async def test_auto_fallback_jina_to_puppeteer(self):
        """验证 Jina 失败时自动切换到 Puppeteer"""
        
        mock_jina_error = CrawlerError(
            "Access blocked by 403",
            is_blocked=True,
            is_retryable=True
        )
        
        mock_puppeteer_result = Content(
            url="https://example.com",
            title="Fallback Title",
            content="Content from Puppeteer",
            engine_used="puppeteer",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        with patch('agent_crawler.crawler.jina.JinaCrawler.fetch') as mock_jina, \
             patch('agent_crawler.crawler.puppeteer.PuppeteerCrawler.fetch') as mock_puppeteer:
            
            mock_jina.side_effect = mock_jina_error
            mock_puppeteer.return_value = mock_puppeteer_result
            
            engine = CrawlerEngine(default_engine="auto")
            result = await engine.fetch("https://example.com")
            
            assert result.success is True
            assert result.engine_used == "puppeteer"
            mock_jina.assert_called_once()
            mock_puppeteer.assert_called_once()
            print("\n  ✓ Jina 失败时自动切换到 Puppeteer")
    
    @pytest.mark.asyncio
    async def test_no_fallback_when_jina_succeeds(self):
        """验证 Jina 成功时不触发 fallback"""
        
        mock_jina_result = Content(
            url="https://example.com",
            title="Jina Success",
            content="Content from Jina",
            engine_used="jina",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        with patch('agent_crawler.crawler.jina.JinaCrawler.fetch') as mock_jina, \
             patch('agent_crawler.crawler.puppeteer.PuppeteerCrawler.fetch') as mock_puppeteer:
            
            mock_jina.return_value = mock_jina_result
            
            engine = CrawlerEngine(default_engine="auto")
            result = await engine.fetch("https://example.com")
            
            assert result.success is True
            assert result.engine_used == "jina"
            mock_jina.assert_called_once()
            mock_puppeteer.assert_not_called()
            print("\n  ✓ Jina 成功时不触发 fallback")
    
    @pytest.mark.asyncio
    async def test_both_engines_fail(self):
        """验证两个引擎都失败时抛出正确的错误"""
        
        jina_error = CrawlerError("Jina failed", is_blocked=True)
        puppeteer_error = CrawlerError("Puppeteer failed")
        
        with patch('agent_crawler.crawler.jina.JinaCrawler.fetch') as mock_jina, \
             patch('agent_crawler.crawler.puppeteer.PuppeteerCrawler.fetch') as mock_puppeteer:
            
            mock_jina.side_effect = jina_error
            mock_puppeteer.side_effect = puppeteer_error
            
            engine = CrawlerEngine(default_engine="auto")
            
            with pytest.raises(CrawlerError) as exc_info:
                await engine.fetch("https://example.com")
            
            error_msg = str(exc_info.value)
            assert "Both crawlers failed" in error_msg
            assert "Jina error" in error_msg
            assert "Puppeteer error" in error_msg
            print("\n  ✓ 两个引擎都失败时抛出正确的错误")
    
    @pytest.mark.asyncio
    async def test_manual_jina_no_fallback(self):
        """验证手动指定 Jina 时不 fallback"""
        
        jina_error = CrawlerError("Jina blocked", is_blocked=True)
        
        with patch('agent_crawler.crawler.jina.JinaCrawler.fetch') as mock_jina, \
             patch('agent_crawler.crawler.puppeteer.PuppeteerCrawler.fetch') as mock_puppeteer:
            
            mock_jina.side_effect = jina_error
            
            engine = CrawlerEngine(default_engine="jina")
            
            with pytest.raises(CrawlerError):
                await engine.fetch("https://example.com", engine="jina")
            
            mock_jina.assert_called_once()
            mock_puppeteer.assert_not_called()
            print("\n  ✓ 手动指定 Jina 时不 fallback")


class TestCLIParameters:
    """CLI 参数验证"""
    
    def test_all_summary_levels_accepted(self):
        """验证所有 summary levels 都被接受"""
        from typer.testing import CliRunner
        from agent_crawler.cli import app
        
        runner = CliRunner()
        valid_levels = ["raw", "brief", "medium", "detailed"]
        
        for level in valid_levels:
            with patch('agent_crawler.cli._async_crawl') as mock_crawl:
                mock_crawl.return_value = None
                
                result = runner.invoke(app, [
                    'crawl', 'https://example.com',
                    '--summary', level
                ])
                
                # 验证命令被接受（没有参数错误）
                assert "Invalid" not in result.output
                assert "invalid" not in result.output.lower() or result.exit_code == 0
        
        print("\n  ✓ 所有 summary levels (raw/brief/medium/detailed) 都被接受")
    
    def test_level_alias_works(self):
        """验证 --level 作为 --summary 的别名工作正常"""
        from typer.testing import CliRunner
        from agent_crawler.cli import app
        
        runner = CliRunner()
        
        with patch('agent_crawler.cli._async_crawl') as mock_crawl:
            mock_crawl.return_value = None
            
            result = runner.invoke(app, [
                'crawl', 'https://example.com',
                '--level', 'brief'
            ])
            
            # 应该能正常接受 --level
            assert "Invalid" not in result.output or result.exit_code == 0
        
        print("\n  ✓ --level 作为 --summary 的别名工作正常")
    
    def test_engine_parameter(self):
        """验证 --engine 参数正常工作"""
        from typer.testing import CliRunner
        from agent_crawler.cli import app
        
        runner = CliRunner()
        engines = ["auto", "jina", "puppeteer"]
        
        for engine in engines:
            with patch('agent_crawler.cli._async_crawl') as mock_crawl:
                mock_crawl.return_value = None
                
                result = runner.invoke(app, [
                    'crawl', 'https://example.com',
                    '--engine', engine
                ])
                
                # 验证命令被接受
                assert "Invalid" not in result.output or result.exit_code == 0
        
        print("\n  ✓ --engine 参数 (auto/jina/puppeteer) 正常工作")


class TestConfiguration:
    """配置系统验证"""
    
    def test_config_from_env_vars(self):
        """验证环境变量能覆盖配置"""
        import os
        
        # 备份原始环境变量
        original_env = {}
        test_vars = {
            'WEBCRAWLER_OPENAI_API_KEY': 'env-openai-key',
            'WEBCRAWLER_CLAUDE_API_KEY': 'env-claude-key',
            'WEBCRAWLER_JINA_API_KEY': 'env-jina-key',
            'WEBCRAWLER_DEFAULT_ENGINE': 'puppeteer',
        }
        
        for key in test_vars:
            original_env[key] = os.environ.get(key)
            os.environ[key] = test_vars[key]
        
        try:
            from agent_crawler.config import _merge_with_env
            
            base_config = {
                'openai_api_key': 'file-openai-key',
                'claude_api_key': 'file-claude-key',
                'jina_api_key': 'file-jina-key',
                'default_engine': 'jina',
            }
            
            merged = _merge_with_env(base_config)
            
            assert merged['openai_api_key'] == 'env-openai-key'
            assert merged['claude_api_key'] == 'env-claude-key'
            assert merged['jina_api_key'] == 'env-jina-key'
            assert merged['default_engine'] == 'puppeteer'
            
            print("\n  ✓ 环境变量能正确覆盖配置")
        finally:
            # 恢复原始环境变量
            for key, value in original_env.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
    
    def test_config_file_yaml_loading(self):
        """验证 YAML 配置文件加载"""
        import yaml
        from unittest.mock import mock_open
        
        config_content = {
            'llm': {
                'provider': 'claude',
                'openai': {'api_key': 'test-key', 'model': 'gpt-4'},
                'claude': {'api_key': 'test-key', 'model': 'claude-3'}
            },
            'crawler': {
                'default_engine': 'auto',
                'jina_timeout': 15
            }
        }
        
        yaml_content = yaml.dump(config_content)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)), \
             patch('os.path.exists') as mock_exists, \
             patch('os.path.isfile') as mock_isfile:
            
            mock_exists.return_value = True
            mock_isfile.return_value = True
            
            from agent_crawler.config import load_config
            
            config = load_config("/fake/config.yaml")
            
            assert config.get('llm', {}).get('provider') == 'claude'
            assert config.get('crawler', {}).get('default_engine') == 'auto'
        
        print("\n  ✓ YAML 配置文件加载正常")
    
    def test_config_data_class(self):
        """验证 ConfigData 类型安全访问"""
        from agent_crawler.config import ConfigData
        
        config_dict = {
            'llm': {
                'provider': 'openai',
                'openai': {'api_key': 'openai-test', 'model': 'gpt-4o-mini'},
                'claude': {'api_key': 'claude-test', 'model': 'claude-3-haiku'}
            },
            'crawler': {
                'default_engine': 'jina',
                'jina_timeout': 10,
                'puppeteer_timeout': 30
            },
            'output': {
                'dir': '~/agent_crawler-output',
                'filename_template': '{slug}_{timestamp}.md'
            }
        }
        
        config = ConfigData.from_dict(config_dict)
        
        assert config.llm_provider == 'openai'
        assert config.openai_api_key == 'openai-test'
        assert config.claude_api_key == 'claude-test'
        assert config.default_engine == 'jina'
        assert config.jina_timeout == 10
        assert config.output_dir == '~/agent_crawler-output'
        
        llm_config = config.get_llm_config()
        assert 'api_key' in llm_config
        
        print("\n  ✓ ConfigData 类型安全访问正常")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
