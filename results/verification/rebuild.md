# MechDesign 재구성 검증

검증 환경은 Linux, Python 3.12 호스트, Debian Linux/amd64 Docker, FreeCAD 1.0.0이었다. CAD 컨테이너는 네트워크 없이 실행했다.

| 예제 | STEP 재개방 실측 | FreeCAD 문서 재개방 |
| --- | --- | --- |
| Base Plate | 20개 통과. 100 × 80 × 10 mm, Ø8 관통홀 4개, 모서리 이격 10 mm | 유효 Solid 1개 |
| X축 이동 조립 | 67개 통과. 각 자세의 5개 부품 ID 및 교차 체적, 이동판 X=-50/0/+50 mm, 이동량 100 mm | 3개 자세에서 각각 유효 Solid 5개 |
| AL 커팅 단동기 | 42개 통과. 700 mm 길이, 자재 0.4 mm, 테라스 2 mm 및 부품 교차 체적 | 유효 Solid 8개 |

[플레이트 JSON](../../projects/base_plate_001/rev_001/validation.json) · [조립 JSON](../../projects/linear_stage_001/rev_001/validation.json) · [커팅 JSON](../../projects/cutting_unit_001/rev_001/validation.json)

- `python -m unittest discover -s tests -v`의 4개 검사로 입력 규격, 부적합 요청 거부, 승인 개정과 자세 범위를 확인했다.
- Chromium에서 기본 모델 자동 로드, 실 형상 렌더, 3D/2D 전환, STEP·FCStd·PDF 다운로드, 조립 자세 전환과 부품 숨김을 확인했다. 한국어 단품 생성 후 길이 100→110 mm 재생성, 부적합한 홀 변경 거부와 이전 개정 보존을 확인했다. 412 px 화면 폭에 페이지가 들어오는지 확인했다.
- FreeCAD API로 FCStd 5개를 다시 열어 Solid를 검사했다. ezdxf로 DXF 5개를 읽고 감사 오류 0개를 확인했다. Poppler에서 PDF 5개의 텍스트와 CONCEPT ONLY 표시를 읽었다.
- X축 예제의 가이드 폭·높이 22 × 16 mm, 이동판 외형 160 × 140 × 16 mm, 서보 외형 45 × 42 × 14 mm는 컨셉 가정이다. 커팅은 베이스 길이에 양 끝 여유 65 mm씩을 사용한다. 자재 폭 40 mm, 커터 폭 16 mm, Cam 반지름 18 mm를 가정했다. 하부 Servo는 56 × 56 × 50 mm의 외형으로 표현했다. 배치 수치는 코드의 모델 정의에서 재현한다.
- 커팅은 정지 배치 컨셉이며 캠·서보의 실동작, 절단 공정 및 안전 승인 요건은 미검증이다. 이송은 세 자세의 간섭만 확인했다. 도면은 컨셉용 에지 투영이다. Windows는 실행 절차를 제공한다.
