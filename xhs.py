import asyncio
import os
import pandas as pd
from datetime import datetime
from playwright.async_api import async_playwright
class XHSCrawler:
    def __init__(self):
        self.browser_data_dir = os.path.join(os.getcwd(), "browser_data")
        self.data_dir = os.path.join(os.getcwd(), "data")
        os.makedirs(self.browser_data_dir, exist_ok=True)
        os.makedirs(self.data_dir, exist_ok=True)
        self.context = None
        self.page = None
    async def start(self):
        """启动浏览器"""
        print("正在启动浏览器...")
        p = await async_playwright().start()
        # 使用持久化上下文保存登录状态
        self.context = await p.chromium.launch_persistent_context(
            user_data_dir=self.browser_data_dir,
            headless=False,  # 必须显示界面以便扫码登录
            viewport={"width": 1280, "height": 800},
            args=["--disable-blink-features=AutomationControlled"] # 尝试规避一些反爬检测
        )
        self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
        self.page.set_default_timeout(60000)
    async def check_login(self):
        """检查并处理登录"""
        print("正在检查登录状态...")
        await self.page.goto("https://www.xiaohongshu.com", wait_until="networkidle")
        await asyncio.sleep(2)
        # 简单的登录检查：看是否有登录按钮
        # 注意：这里选择器可能需要根据实际页面调整，但通常 text="登录" 是有效的
        try:
            login_btn = await self.page.query_selector('div.login-container, .login-btn, text="登录"')
            # 如果能找到明显的登录按钮，或者 URL 被重定向，则需要登录
            # 小红书现在通常弹窗登录，不登录只能看少量内容
            
            # 更可靠的方法：看是否能找到用户头像/个人中心入口
            user_profile = await self.page.query_selector('a[href*="/user/profile"]')
            
            if not user_profile:
                print("\n=== 需要登录 ===")
                print("请在打开的浏览器窗口中完成登录（扫码或手机号）。")
                print("登录完成后，脚本将自动继续...")
                
                # 点击登录按钮唤起弹窗（如果还没弹）
                if login_btn and await login_btn.is_visible():
                    await login_btn.click()
                
                # 循环检查直到登录成功
                while True:
                    await asyncio.sleep(2)
                    user_profile = await self.page.query_selector('a[href*="/user/profile"]')
                    if user_profile:
                        print("检测到登录成功！")
                        break
            else:
                print("已检测到登录状态。")
                
        except Exception as e:
            print(f"登录检查出现小问题（不影响继续尝试）: {e}")
    async def search_posts(self, keyword, limit=5):
        """搜索笔记并返回链接列表"""
        print(f"\n正在搜索: {keyword}")
        url = f"https://www.xiaohongshu.com/search_result?keyword={keyword}&source=web_search_result_notes"
        await self.page.goto(url, wait_until="domcontentloaded")
        await asyncio.sleep(3) # 等待结果加载
        posts = []
        # 获取搜索结果卡片
        # 小红书搜索结果通常是 section 或 div class="feeds-container" 下的 a 标签
        # 你的代码使用了 a[href*="/search_result/"]，我们沿用并增加容错
        links = await self.page.query_selector_all('a[href*="/explore/"], a[href*="/search_result/"]')
        
        # 去重
        seen = set()
        for link in links:
            if len(posts) >= limit:
                break
                
            href = await link.get_attribute('href')
            if not href: continue
            
            # 处理相对路径
            if not href.startswith('http'):
                full_url = f"https://www.xiaohongshu.com{href}"
            else:
                full_url = href
                
            if full_url in seen:
                continue
            
            # 尝试获取标题
            # 标题通常在下方的 extra info 里，或者 footer
            # 简单起见，我们先存 URL，进详情页再拿标题更准
            title = "未知标题" 
            try:
                # 尝试找同级或子级文本
                txt = await link.inner_text()
                if txt:
                     # 粗略取一部分作为标题
                     title = txt.replace('\n', ' ').strip()[:30]
            except:
                pass
            seen.add(full_url)
            posts.append({"url": full_url, "title": title})
            
        print(f"找到 {len(posts)} 篇相关笔记")
        return posts
    async def crawl_comments(self, post_url):
        """爬取单篇笔记的评论"""
        print(f"正在处理笔记: {post_url} ...")
        try:
            await self.page.goto(post_url, wait_until="domcontentloaded")
            await asyncio.sleep(2)
            
            # === 下滑加载评论 ===
            # 将页面滚动几次以触发评论加载
            for _ in range(3):
                await self.page.mouse.wheel(0, 1000)
                await asyncio.sleep(1)
            # 尝试点击“查看更多评论”
            # 小红书评论区有时是折叠的
            more_btns = await self.page.query_selector_all('text="查看更多评论", text="展开更多评论"')
            for btn in more_btns:
                if await btn.is_visible():
                    try:
                        await btn.click()
                        await asyncio.sleep(1)
                    except:
                        pass
            
            # === 提取评论 ===
            comments_data = []
            
            # 你的代码提供了非常棒的选择器列表，我直接复用并优化
            comment_selectors = ["div.comment-item", "div.comment-inner-container"]
            
            found_comments = []
            for sel in comment_selectors:
                found_comments = await self.page.query_selector_all(sel)
                if found_comments:
                    break
            
            print(f"  - 发现约 {len(found_comments)} 个评论元素")
            for el in found_comments:
                try:
                    # 用户名
                    user_el = await el.query_selector('a.name, span.name, .user-name')
                    user = await user_el.inner_text() if user_el else "匿名"
                    
                    # 内容
                    content_el = await el.query_selector('.content, .comment-content')
                    content = await content_el.inner_text() if content_el else ""
                    
                    # 时间/IP
                    info_el = await el.query_selector('.date, .time, .ip-location')
                    info = await info_el.inner_text() if info_el else ""
                    
                    if content:
                        comments_data.append({
                            "user": user,
                            "content": content,
                            "info": info,
                            "source_url": post_url
                        })
                except Exception as e:
                    continue
            
            return comments_data
        except Exception as e:
            print(f"  - 处理笔记失败: {e}")
            return []
    async def close(self):
        if self.context:
            await self.context.close()
async def main():
    crawler = XHSCrawler()
    await crawler.start()
    
    try:
        await crawler.check_login()
        
        keyword = input("\n请输入搜索关键词 (直接回车默认'Python'): ").strip() or "Python"
        limit_str = input("请输入爬取笔记数量 (默认5): ").strip()
        limit = int(limit_str) if limit_str.isdigit() else 5
        
        posts = await crawler.search_posts(keyword, limit)
        
        all_comments = []
        for i, post in enumerate(posts):
            print(f"\n[{i+1}/{len(posts)}] 正在爬取: {post.get('title', '无标题')}")
            comments = await crawler.crawl_comments(post['url'])
            all_comments.extend(comments)
            # 随机等待，防风控
            await asyncio.sleep(2)
            
        # 保存结果
        if all_comments:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"xhs_comments_{keyword}_{timestamp}.csv"
            filepath = os.path.join(crawler.data_dir, filename)
            
            df = pd.DataFrame(all_comments)
            df.to_csv(filepath, index=False, encoding='utf-8-sig') # utf-8-sig 防止Excel乱码
            
            print(f"\n=== 爬取完成 ===")
            print(f"共获取 {len(all_comments)} 条评论")
            print(f"结果已保存至: {filepath}")
        else:
            print("\n未能获取到任何评论。")
            
    finally:
        # 输入任意键退出，或者直接关闭
        input("\n按回车键关闭浏览器并结束程序...")
        await crawler.close()
if __name__ == "__main__":
    asyncio.run(main())