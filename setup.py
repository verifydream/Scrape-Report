from setuptools import setup, find_packages
from pathlib import Path

setup(
    name="scrape-report",
    version="0.1.0",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    include_package_data=True,
    install_requires=[
        "click>=8.0",
        "scrapy>=2.11",
        "weasyprint>=60.0",
        "jinja2>=3.1",
        "pyyaml>=6.0",
    ],
    entry_points={
        "console_scripts": [
            "scrape-report=scrape_report.cli:cli",
        ],
    },
    package_data={
        "scrape_report": ["templates/*.html"],
    },
    python_requires=">=3.10",
)
