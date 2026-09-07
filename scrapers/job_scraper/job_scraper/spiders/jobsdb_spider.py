import scrapy


class JobsdbSpiderSpider(scrapy.Spider):
    name = "jobsdb_spider"
    allowed_domains = ["hk.jobsdb.com"]
    start_urls = ["https://hk.jobsdb.com/software-engineer-jobs"]

    def parse(self, response):
        self.logger.info("Parsing page: %s", response.url)
        pass
