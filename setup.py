from setuptools import setup, find_packages
import os

# Read the contents of README file
this_directory = os.path.abspath(os.path.dirname(__file__))
with open(os.path.join(this_directory, 'README.md'), encoding='utf-8') as f:
    long_description = f.read()

# Read requirements
with open('requirements.txt') as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith('#')]

setup(
    name="multiagentsystem",
    version="1.0.0",
    author="Multi-Agent System Team",
    author_email="team@multiagentsystem.dev",
    description="An advanced multi-agent system for automated software development and project management",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/multiagentsystem/multiagentsystem",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.4.3",
            "pytest-asyncio>=0.21.1",
            "pytest-cov>=4.1.0",
            "black>=23.11.0",
            "flake8>=6.1.0",
            "mypy>=1.7.1",
            "pre-commit>=3.6.0",
            "isort>=5.12.0",
        ],
        "monitoring": [
            "prometheus-client>=0.19.0",
            "grafana-api>=1.0.3",
            "elasticsearch>=8.11.0",
        ],
        "cloud": [
            "boto3>=1.34.0",
            "google-cloud-storage>=2.10.0",
            "azure-storage-blob>=12.19.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "mas=main:app",
            "multiagent=main:app",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.yaml", "*.yml", "*.json", "*.txt", "*.md"],
        "templates": ["*.j2", "*.html"],
        "config": ["*.yaml", "*.yml"],
        "docs": ["*.md", "*.rst"],
    },
    zip_safe=False,
    keywords="multi-agent ai automation development devops",
    project_urls={
        "Bug Reports": "https://github.com/multiagentsystem/multiagentsystem/issues",
        "Source": "https://github.com/multiagentsystem/multiagentsystem",
        "Documentation": "https://multiagentsystem.readthedocs.io/",
        "Funding": "https://github.com/sponsors/multiagentsystem",
    },
)
