"""Setup script for bond-async."""

import pathlib

from setuptools import setup, find_packages

# The directory containing this file
HERE = pathlib.Path(__file__).parent

# The text of the README file
README = (HERE / "README.md").read_text()

setup(
    name="bond_async",
    version="0.3.0",
    packages=find_packages(exclude=['tests']),
    # PEP 561: tells type checkers such as mypy to use the package's annotations.
    package_data={"bond_async": ["py.typed"]},

    author="Olibra LLC",
    author_email="mobiledev@olibra.io",
    description="Asynchronous Python wrapper library over Bond Local API",
    long_description=README,
    long_description_content_type="text/markdown",
    keywords="bond local api async",

    # aiohttp 3.14.4 is the first release with fixes for all the advisories
    # that reach the aiohttp client, and aiohttp 3.14 requires Python 3.10.
    python_requires=">=3.10",
    install_requires=[
        "aiohttp>=3.14.4"
    ],

    url="https://github.com/bondhome/bond-async",
    license="MIT",
    classifiers=[
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3 :: Only",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Topic :: Home Automation",
        "Typing :: Typed"
    ]
)
