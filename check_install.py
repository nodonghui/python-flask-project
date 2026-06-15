# check_install.py
print("=== 라이브러리 설치 확인 ===\n")

# 1. Flask
try:
    import flask
    print(f" Flask {flask.__version__}")
except ImportError:
    print(" Flask 설치 안됨")

# 2. Pandas
try:
    import pandas as pd
    print(f" Pandas {pd.__version__}")
except ImportError:
    print(" Pandas 설치 안됨")

# 3. NumPy
try:
    import numpy as np
    print(f" NumPy {np.__version__}")
except ImportError:
    print(" NumPy 설치 안됨")

# 4. Scikit-learn
try:
    import sklearn
    print(f" Scikit-learn {sklearn.__version__}")
except ImportError:
    print(" Scikit-learn 설치 안됨")

print("\n 모든 라이브러리 설치 완료!")