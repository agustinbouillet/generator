#!/usr/bin/env python
import os
from codecs import open
from shutil import rmtree

from setuptools import find_packages, setup

package = 'generator'
python_requires = ">=3.10"
here = os.path.abspath(os.path.dirname(__file__))

install_requires = []
extras_requires = {'unidecode': []}
test_requires = []

about = {}
with open(os.path.join(here, package, '__version__.py'), 'r', 'utf-8') as f:
    exec(f.read(), about)

with open('README.md', 'r', 'utf-8') as f:
    readme = f.read()

setup(
    name=about['__title__'],
    version=about['__version__'],
    description=about['__description__'],
    long_description=readme,
    long_description_content_type='text/markdown',
    author=about['__author__'],
    author_email=about['__author_email__'],
    url=about['__url__'],
    license=about['__license__'],
    #packages=[package],
    packages=find_packages(include=['generator', 'generator.*']),
    package_data={
        '': ['LICENSE'],
    },
    package_dir={'generator': 'generator'},
    include_package_data=True,
    python_requires=python_requires,
    install_requires=install_requires,
    zip_safe=False,
    cmdclass={},
    project_urls={},
    classifiers=[
        'Development Status :: 5 - Production/Stable',
        'Intended Audience :: Developers',
        'Natural Language :: English',
        'Programming Language :: Python',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
    ],
    entry_points={'console_scripts': ['generator=generator.__main__:main']},
)
