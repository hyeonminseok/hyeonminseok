"""Small declarative model catalog. All dimensions use millimeters."""

import math
import re


CATALOG = {
    "plate": {"length":100, "width":80, "thickness":10, "diameter":8, "offset":10},
    "stage": {"length":400, "width":300, "thickness":20, "stroke":100},
    "cutting": {"cut_length":700, "material_thickness":0.4, "terrace":2},
}


def identifier(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}",value):
        raise ValueError("프로젝트 ID에 영문, 숫자, 밑줄 또는 하이픈을 사용하세요.")
    return value


def natural_plate(text):
    if not isinstance(text,str) or len(text)>2000:
        raise ValueError("자연어 요청은 2,000자 이내여야 합니다.")
    number = r"(-?[0-9]+(?:\.[0-9]+)?)"
    sep = r"\s*[×xX*]\s*"
    dimensions = re.fullmatch(
        r"\s*(?:베이스\s*플레이트|base plate)\s*"+sep.join([number]*3)
        +r"\s*mm\s*[.\n]\s*(?:Ø|ø|지름\s*)"+number
        +r"\s*(?:mm\s*)?관통\s*홀\s*4\s*개\s*(?:각\s*)?모서리(?:에서|\s*기준)\s*"
        +number+r"\s*mm\.?\s*",text,re.I)
    if not dimensions:
        raise ValueError("지원 형식은 ‘베이스 플레이트 100 × 80 × 10 mm. Ø8 관통홀 4개 각 모서리에서 10 mm.’입니다.")
    return dict(zip(CATALOG["plate"],map(float,dimensions.groups())))


def normalize(kind, values):
    if not isinstance(kind,str) or kind not in CATALOG or not isinstance(values,dict):
        raise ValueError("모델 유형과 파라미터를 확인하세요.")
    defaults = CATALOG[kind]
    if values.keys()-defaults.keys():
        raise ValueError("지원 범위 밖의 파라미터가 있습니다.")
    params = defaults | values
    for key,value in params.items():
        if type(value) not in (int,float) or not .01<=value<=5000 or not math.isfinite(value):
            raise ValueError(f"{key}는 0.01~5000 mm 범위의 유한한 수여야 합니다.")
    if kind=="plate":
        length,width,_,diameter,offset=params.values()
        if offset<=diameter/2 or min(length,width)-2*offset<=diameter:
            raise ValueError("관통홀 외곽이 판이나 다른 홀과 겹칩니다.")
    elif kind=="stage":
        if params["width"]<210 or params["length"]<240 or params["stroke"]>params["length"]-220:
            raise ValueError("LM Guide와 이동판에 필요한 폭·길이 또는 Stroke를 확인하세요.")
    elif params["terrace"]>=20 or params["material_thickness"]>10 or params["cut_length"]<60:
        raise ValueError("커팅 컨셉은 길이 ≥60 mm, 두께 ≤10 mm, 테라스 <20 mm 범위입니다.")
    return params, {"specified":values,"assumed":{k:v for k,v in defaults.items() if k not in values}}
