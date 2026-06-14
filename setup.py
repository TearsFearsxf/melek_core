from setuptools import setup, find_packages
import os

this_directory = os.path.abspath(os.path.dirname(__file__))
with open(os.path.join(this_directory, "README.md"), encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="melek_core",
    version="1.0.0",
    description="Melek AI - Çekirdek Orkestratör ve Self-Healing Motoru",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Melek AI Development",
    packages=find_packages(),
    install_requires=[
        "psutil",
    ],
    python_requires=">=3.7",
)
