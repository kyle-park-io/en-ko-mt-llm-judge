"""42건의 사람 수정에 오류 갈래를 붙여 results/herald-edits.csv를 쓰고 갈래별 건수를 센다.

갈래는 MQM의 Accuracy, Fluency, Terminology, Style, Locale(google/wmt-mqm-human-evaluation README)에
입력 오류를 더한 것이다. 갈래 판정은 2026-12-03 이 세션이 hunks.txt를 읽고 붙인 값이고, 사람 채점과의
일치는 아직 재지 않았다.
"""
import collections, csv, json, sys
from pathlib import Path

work = Path(".work/herald-lineage")
out = Path(__file__).parent / "results" / "herald-edits.csv"
pairs = json.load((work / "pairs.json").open())
NAMES = {"A+": "정확성: 덧붙임", "A": "정확성: 뜻이 흐림", "IN": "입력: 원문 수집 실패",
         "TN": "용어: 고유명사와 계정 표기", "T": "용어: 업계 용어", "L": "로케일: 링크를 한국 계정 글로 바꾸기",
         "S": "문체: 채널 문구", "F": "유창성: 조사, 어순, 낱말"}
TAGS = {
 0: ("IN", "X 아티클 본문을 받지 못해 링크만 번역됨. 사람이 아티클 전체를 따로 옮겨 붙임"),
 1: ("L", "인용한 본 계정 글 링크를 한국 계정 글 링크로 바꿈"),
 2: ("T S F", "종목→토큰화 주식, 「열려 있습니다」→「거래가 가능합니다」, 조사"),
 3: ("F", "문장 뜻은 같고 표현을 다듬음"),
 4: ("TN S", "Mantle Vault를 맨틀 볼트로 음역, 안내 문구를 「확인해보세요」 꼴로"),
 5: ("F", "어순과 조사"),
 6: ("T", "생애주기→라이프사이클"),
 7: ("F", "조사와 동사 고르기"),
 8: ("L S F", "링크 바꾸기, 안내 문구, 목록 끝 명사(확보, 제공)"),
 9: ("F", "낱말 고르기"),
 10: ("A F", "「거래소 밖에서도」의 뜻을 「거래소에 머물던 종목을 온체인에서도」로 분명히 함"),
 11: ("L", "링크 바꾸기"),
 12: ("F", "주어와 동사 구조"),
 13: ("A F", "「손꼽히는」을 「최대 … 중 하나」로, 담보 문장의 조사"),
 14: ("L T F", "링크 바꾸기, 기존→전통 금융, 「온체인에서」 중복"),
 15: ("T S", "계층→레이어, L1→레이어 1, 안내 문구"),
 16: ("L TN S", "링크 바꾸기, Mantle DeFi Vault를 맨틀 디파이 볼트로, 안내 문구"),
 17: ("F", "조사와 동사"),
 18: ("S", "기능 설명 문구"),
 19: ("A F", "「프리 IPO 단계」를 「프리 IPO 투자 기회」로, 문장 구조"),
 20: ("T", "숫자→수치, 글→아티클"),
 21: ("S", "안내 문구"),
 22: ("TN", "인물 이름 표기를 계정 표기 @Gem3a로"),
 23: ("TN S", "인물 표기, 행사 안내 문구"),
 24: ("S", "「출시되었습니다」→「라이브로 제공됩니다」"),
 25: ("T", "마켓→시장"),
 26: ("T F", "Atomic RFQ 표기, 조사"),
 27: ("T S F", "Fluxion Points 영문 유지, 안내 문구, 목록 끝 명사"),
 28: ("T", "L2→레이어 2"),
 29: ("L", "링크 바꾸기"),
 30: ("TN F", "인물 표기, 낱말 더함"),
 31: ("L S F", "링크 바꾸기, 안내 문구, 문장 구조"),
 32: ("TN", "인물 표기"),
 33: ("L", "링크 바꾸기"),
 34: ("TN T", "Mantle→맨틀, Day→데이, 기관용→기관급, 빌드→개발"),
 35: ("S F", "「열려 있습니다」→「거래가 가능합니다」, 조사"),
 36: ("F", "늘어→증가해"),
 37: ("A+", "원문에 없는 국내 참여 제한 안내 문장을 덧붙임"),
 38: ("TN", "인물 표기"),
 39: ("L TN", "링크 바꾸기, Mantle RWA Day를 맨틀 RWA 데이로"),
 40: ("TN F", "Mantle Super Portal을 맨틀 슈퍼 포탈로, 낱말"),
 41: ("TN", "협력사 표기를 계정 표기로"),
}
assert len(TAGS) == len(pairs) == 42
count = collections.Counter()
with out.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["번호", "원문 링크", "오류 갈래", "고친 내용"])
    for i, p in enumerate(pairs):
        codes, note = TAGS[i]
        count.update(codes.split())
        w.writerow([i, "https://x.com/i/status/" + p["item_id"].removeprefix("x:"),
                    "; ".join(NAMES[c] for c in codes.split()), note])
for c, n in count.most_common():
    print(f"{NAMES[c]}\t{n}")
