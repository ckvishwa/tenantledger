import subprocess


def vacuum_database():
    subprocess.run(["vacuumdb", "--analyze", "--all", "--quiet"], check=True, shell=False)
