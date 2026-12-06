# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import argparse
import csv

import config


공부시간_과목명 = {
    "수학": "수학",
    "math": "수학",
    "영어": "영어",
    "english": "영어",
    "물리": "물리",
    "physics": "물리",
    "프로그래밍": "프로그래밍",
    "programming": "프로그래밍",
}


def 공부시간_과목명으로_바꾸기(분류):
    검색이름 = "".join(분류.split()).casefold()
    return 공부시간_과목명.get(검색이름, 분류)


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        if 설정.get("이름") == "공부시간" and 분류:
            분류 = 공부시간_과목명으로_바꾸기(분류)

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 분류별_집계하기(남김):
    """기록을 한 번 돌며 과목별 통계와 전체 합계를 구한다."""
    합계 = {}
    건수 = {}
    최대 = {}
    전체합 = 0

    for 날짜, 분류, 값 in 남김:
        합계[분류] = 합계.get(분류, 0) + 값
        건수[분류] = 건수.get(분류, 0) + 1
        최대[분류] = max(최대.get(분류, 값), 값)
        전체합 += 값

    return 합계, 건수, 최대, 전체합


def 집계를_CSV로_저장하기(경로, 행들):
    """집계 결과를 새 CSV 파일에 저장한다."""
    try:
        with open(경로, "x", encoding="utf-8-sig", newline="") as 파일:
            작성기 = csv.writer(파일)
            작성기.writerow(["분류", "합계", "건수", "최댓값", "단위"])
            작성기.writerows(행들)
    except FileExistsError:
        raise SystemExit(f"이미 있는 파일입니다. 새 파일 이름을 지정하세요: {경로}") from None
    except OSError as 오류:
        raise SystemExit(f"CSV를 저장하지 못했습니다: {오류}") from None
    print(f"\nCSV 저장 완료: {경로}")


def 분석하고_출력하기(남김, 설정, 내보낼_경로=None):
    """분류별 통계를 출력하고, 요청하면 같은 집계를 CSV로 저장한다."""
    단위 = 설정["단위"]
    합계, 건수, 최대, 전체합 = 분류별_집계하기(남김)
    합계_순서 = sorted(합계, key=lambda k: -합계[k])

    print()
    print("[분류별 합계]")
    for 분류 in 합계_순서:
        print("  %-12s %10s %s" % (분류, format(합계[분류], ","), 단위))

    print()
    print("[분류별 건수]")
    for 분류 in sorted(건수, key=lambda k: -건수[k]):
        print("  %-12s %10s 건" % (분류, format(건수[분류], ",")))

    print()
    print("[분류별 최댓값]")
    for 분류 in sorted(최대, key=lambda k: -최대[k]):
        print("  %-12s %10s %s" % (분류, format(최대[분류], ","), 단위))

    print()
    if 남김:
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

    if 내보낼_경로 is not None:
        행들 = [(분류, 합계[분류], 건수[분류], 최대[분류], 단위) for 분류 in 합계_순서]
        집계를_CSV로_저장하기(내보낼_경로, 행들)


def 명령줄_읽기():
    파서 = argparse.ArgumentParser(description="기록 CSV를 분류별로 집계합니다.")
    파서.add_argument(
        "도메인", nargs="?", choices=config.DOMAINS,
        default=config.사용할_도메인, help="분석할 데이터 이름",
    )
    파서.add_argument("--find", metavar="분류", help="이 분류의 기록만 요약합니다.")
    파서.add_argument("--export", metavar="파일", help="집계 결과를 새 CSV 파일에 저장합니다.")
    인자 = 파서.parse_args()
    if 인자.find is not None:
        인자.find = 인자.find.strip()
        if not 인자.find:
            파서.error("--find 뒤에 검색할 이름을 입력하세요.")
    return 인자


def main():
    인자 = 명령줄_읽기()
    설정 = config.DOMAINS[인자.도메인]
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    if 인자.find is not None:
        이름 = 인자.find
        if 인자.도메인 == "공부시간":
            이름 = 공부시간_과목명으로_바꾸기(이름)
        남김 = [기록 for 기록 in 남김 if 기록[1] == 이름]
        print(f"\n[검색 결과: {이름}] {len(남김)}건")
        if not 남김:
            print("해당 분류의 기록이 없습니다.")
            return

    분석하고_출력하기(남김, 설정, 인자.export)


if __name__ == "__main__":
    main()
