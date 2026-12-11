from setuptools import setup


setup(
    name="ball_sorter",
    version="0.0.1",
    packages=["ball_sorter_ros", "ball_sorter", "ball_sorter.domain"],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/ball_sorter"]),
        ("share/ball_sorter", ["package.xml"]),
    ],
    scripts=["scripts/publish_targets.sh"],
    install_requires=["setuptools"],
    tests_require=["pytest"],
    entry_points={"console_scripts": ["ball_sorter = ball_sorter_ros.node:main"]},
)
