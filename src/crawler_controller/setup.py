from setuptools import setup

package_name = 'crawler_controller'

setup(
    name=package_name,
    version='0.0.0',
    packages=[],
    py_modules=[
        'crawler_driver',
        'crawler_node',
        'crawler_gui'
    ],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='user',
    maintainer_email='user@example.com',
    description='Crawler Robot Controller Package',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'crawler_brain = crawler_driver:main',
            'crawler_node = crawler_node:main',
            'crawler_gui = crawler_gui:main',
        ],
    },
)