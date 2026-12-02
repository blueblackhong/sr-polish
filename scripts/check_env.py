# sr-polish 실행 전에 Python 버전과 openpyxl 설치 여부를 확인한다(설치는 하지 않는다)
import sys

sys.stdout.reconfigure(encoding="utf-8")

print(f"Python {sys.version.split()[0]}")
if sys.version_info < (3, 8):
    print("Python 3.8 이상이 필요합니다.")
    sys.exit(3)

try:
    import openpyxl
except ImportError:
    print("openpyxl 없음. 설치 명령: python -m pip install openpyxl==3.1.5")
    sys.exit(2)

print(f"openpyxl {openpyxl.__version__}")
sys.exit(0)
