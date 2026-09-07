import scrapy

class JobsdbSpider(scrapy.Spider):
    name = "jobsdb"
    allowed_domains = ["hk.jobsdb.com"]
    start_urls = ["https://hk.jobsdb.com/software-engineer-jobs"]
    max_pages = 3

    def parse(self, response):
        current_page = response.meta.get('current_page', 1)
        self.logger.info("Parsing page %s: %s", current_page, response.url)

        job_cards = response.css('article, div[data-automation="job-card"]')

        for card in job_cards:
            title = card.css('a[data-automation="jobTitle"]::text, h1 a::text').get()
            company = card.css('a[data-automation="jobCompany"]::text, span[data-automation="jobCompany"]::text').get()
            job_url = card.css('a[data-automation="jobTitle"]::attr(href)').get()

            if title:
                yield {
                    'page': current_page,
                    'title': title.strip(),
                    'company': company.strip() if company else None,
                    'job_url': response.urljoin(job_url) if job_url else None
                }

        next_page_num = current_page + 1
        next_page = response.css(f'a[data-automation="page-{next_page_num}"]::attr(href)').get()

        if next_page and next_page_num <= self.max_pages:
            yield response.follow(
                next_page,
                callback=self.parse,
                meta={'current_page': next_page_num}
            )