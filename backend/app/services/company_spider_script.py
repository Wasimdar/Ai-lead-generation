import os
import sys
import logging

# Add the project root directory to sys.path dynamically
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app.services.company_spider import CompanySpider
from scrapy.crawler import CrawlerProcess
import json

logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stderr)
        ]
    )


def main():
    platform = sys.argv[1]
    query = sys.argv[2]
    location = sys.argv[3]
    results = []

    logging.debug(f"Starting spider with platform={platform}, query={query}, location={location}")

    class CollectorSpider(CompanySpider):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.results = results

        def parse(self, response):
            for obj in super().parse(response):
                if isinstance(obj, dict):   # ✅ only keep real items
                    results.append(obj)
                    yield obj
                else:
                    yield obj  # allow requests (pagination) but don't store

    process = CrawlerProcess(settings={"LOG_LEVEL": "ERROR"})
    process.crawl(CollectorSpider, platform=platform, query=query, location=location)
    process.start()

    logging.debug(f"Spider finished with results: {results}")
    print(json.dumps(results))

if __name__ == '__main__':
    main()
