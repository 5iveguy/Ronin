from setuptools import setup, find_packages

setup(
    name="ronin",
    version="1.0",
    packages=find_packages(),

    install_requires=[
        "requests"
    ],

    entry_points={
        "console_scripts": [
            "ronin=cli:main",
        ],
    },

    author="Ronin",
    description="Ronin Security & Lead Intelligence CLI",
)
