# MechDesign

FreeCAD 기반 산업 자동화 설비 컨셉 작업대입니다. 브라우저에서 새 설계, 치수 변경, 3D 형상, 투상 도면, 개정별 실측을 확인할 수 있습니다.

## Windows에서 시작

GitHub에서 ZIP을 내려받아 모두 풀고, 이 README와 `mechdesign` 폴더가 함께 있는 위치를 PowerShell에서 엽니다. Python 3.12로 실행합니다.

```powershell
py -3.12 -m mechdesign.ui --root .\projects --port 0
```

출력된 주소를 같은 PC의 브라우저에서 엽니다. 터미널은 켜 둡니다. 실행 중단은 Ctrl+C입니다. 가변 포트 대신 8765를 쓰려면 `--port 8765`를 지정합니다. Linux에서는 프로젝트 폴더에서 `python3.12 -m mechdesign.ui --root projects --port 0`을 실행합니다.

예제 조회에는 Python 표준 라이브러리만 필요합니다. 3D HTML 파일을 브라우저에서 직접 열 수도 있습니다. [플레이트 3D](projects/base_plate_001/rev_001/viewer.html) · [이송 조립 3D](projects/linear_stage_001/rev_001/viewer.html) · [커팅 컨셉 도면](projects/cutting_unit_001/rev_001/model/drawing.pdf)

## 새 형상 만들기

Docker Desktop의 Linux 컨테이너를 시작하고 프로젝트 폴더에서 FreeCAD 이미지를 빌드합니다. 빌드에는 인터넷이 필요합니다. CAD 실행 컨테이너는 네트워크 없이 작동합니다.

```powershell
docker build --platform linux/amd64 -t mechdesign-freecad .
```

Linux에서 호스트 UID·GID가 1000이 아니면 빌드할 때 `--build-arg CAD_UID=$(id -u) --build-arg CAD_GID=$(id -g)`를 추가합니다. 이 값으로 출력 디렉터리에 기록할 컨테이너 사용자를 만듭니다.

1. UI에서 모델 유형을 선택합니다. **예제 채우기**로 베이스 플레이트의 지원 자연어 문장이나 다른 모델의 기본 치수를 확인합니다.
2. **형상 생성**을 누릅니다. 자연어를 비우면 오른쪽의 치수 입력값을 사용합니다.
3. 결과가 검증되면 새 Revision이 생깁니다. 3D에서 부품을 표시하거나 숨기고, 이송 모델의 대기·중간·끝 자세를 선택합니다.
4. **2D 도면** 및 **STEP·FCStd·PDF·DXF** 링크로 저장합니다. 검증 JSON과 독립 3D HTML도 개정 폴더에 생성됩니다.

직접 FreeCAD Python을 설치한 환경에는 `--backend native --freecad-python <python 실행 파일> --freecad-module-dir <FreeCAD 모듈 디렉터리>` 옵션이 있습니다. 설치판과 Python ABI가 일치해야 합니다. 이 실행 방식의 격리는 별도 프로세스와 임시 출력 폴더 범위입니다. 기본 Docker 방식은 읽기 전용 코드, 제한된 출력 마운트, 네트워크 차단을 적용합니다.

## 재구성 범위

| 예제 | 검증 대상 |
| --- | --- |
| 베이스 플레이트 | 100 × 80 × 10 mm, Ø8 홀 4개, X/Y 외곽에서 10 mm |
| X축 이송 조립 | 400 × 300 × 20 mm 베이스, 가이드 2개, 이동판과 서보 외형, 100 mm Stroke |
| AL 커팅 단동기 | 절단 길이 700 mm, 자재 0.4 mm, 테라스 2 mm, Cam·Servo Z·Stripper·Nest 배치 |

원래 소스와 백업이 없어 확인된 요구사항으로 다시 구현했습니다. 이 버전의 이송 간섭 검사는 대기·중간·끝 자세에서 수행합니다. 도면은 FreeCAD 형상의 에지를 투영한 컨셉 도면입니다. 제작 공차, 안전 승인, 기존 스프린트 기능과 이력의 복원은 검증 범위 밖입니다. Windows 실행 절차를 제공하며 실제 회귀는 Linux에서 수행했습니다. [작업 상태와 검증 범위](docs/WORKSPACE_HANDOFF.md)

```text
python -m unittest discover -s tests -v
```
