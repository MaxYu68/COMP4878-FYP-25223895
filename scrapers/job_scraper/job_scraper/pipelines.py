# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
import logging
import os

import mysql.connector
from itemadapter import ItemAdapter

logger = logging.getLogger(__name__)


class JobScraperPipeline:
    def process_item(self, item):
        if not getattr(self, "conn", None) or not self.conn.is_connected():
            self.conn = mysql.connector.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=int(os.getenv("DB_PORT", "3306")),
                user=os.getenv("DB_USER", "fyp_user"),
                password=os.getenv("DB_PASSWORD", "userpassword"),
                database=os.getenv("DB_NAME", "fyp_career_db"),
                charset="utf8mb4",
                autocommit=True,
            )

        data = ItemAdapter(item)

        cursor = self.conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO Jobs (job_title, company, requirements, skills, source_url)
                VALUES (%s, %s, %s, NULL, %s)
                ON DUPLICATE KEY UPDATE
                    job_title = VALUES(job_title),
                    company = VALUES(company),
                    requirements = VALUES(requirements)
                """,
                (
                    data.get("title"),
                    data.get("company"),
                    data.get("requirements_list"),
                    data.get("job_url"),
                ),
            )
            logger.info("Saved job to MySQL: %s", data.get("job_url"))
        finally:
            cursor.close()

        return item
