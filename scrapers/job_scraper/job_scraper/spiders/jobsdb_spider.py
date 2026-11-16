import scrapy

class JobsdbSpider(scrapy.Spider):
    name = "jobsdb"
    allowed_domains = ["hk.jobsdb.com"]
    start_urls = ["https://hk.jobsdb.com/software-engineer-jobs"] #data analyst*3, IT support*3
    max_pages = 3

    def parse(self, response):
        current_page = response.meta.get('current_page', 1)
        self.logger.info("Parsing page %s: %s", current_page, response.url)

        job_cards = response.css('article, div[data-automation="job-card"]')

        for card in job_cards:
            title = card.css('a[data-automation="jobTitle"]::text, h1 a::text').get()
            company = card.css('a[data-automation="jobCompany"]::text, span[data-automation="jobCompany"]::text').get()
            job_url = card.css('a[data-automation="jobTitle"]::attr(href)').get()

            if title and job_url:
                full_job_url = response.urljoin(job_url)

                item_data = {
                    'page': current_page,
                    'title': title.strip(),
                    'company': company.strip() if company else None,
                    'job_url': full_job_url
                }

                yield response.follow(
                    full_job_url,   
                    callback=self.parse_detail, 
                    cb_kwargs={'item_data': item_data}
                )

        next_page_num = current_page + 1
        next_page = response.css(f'a[data-automation="page-{next_page_num}"]::attr(href)').get()

        if next_page and next_page_num <= self.max_pages:
            yield response.follow(
                next_page,
                callback=self.parse,
                meta={'current_page': next_page_num}
            )

    def parse_detail(self, response, item_data):
        # 1. 優先抓取所有 <li> 標籤內的文字 (這些就是自然的 Requirement Bullet Points)
        li_items = response.css('div[data-automation="jobAdDetails"] li *::text').getall()
        
        # 清洗每個 <li> 項目：去除多餘空格並過濾掉太短的空白行
        cleaned_bullets = [item.strip() for item in li_items if item.strip() and len(item.strip()) > 3]

        # 2. 備援機制 (Fallback)：如果該頁面 HR 沒有用 <ul>/<li> 列表，才回退抓取所有文字段落
        if not cleaned_bullets:
            p_items = response.css('div[data-automation="jobAdDetails"] p *::text').getall()
            cleaned_bullets = [item.strip() for item in p_items if item.strip() and len(item.strip()) > 10]

        # 3. 將列表轉換成點陣式的乾淨字串，或者直接存成 List 陣列
        item_data['requirements_list'] = cleaned_bullets  # 存成 Array 方便後續按條目做 SBERT
        item_data['cleaned_description'] = "\n".join([f"• {bullet}" for bullet in cleaned_bullets])
        
        yield item_data