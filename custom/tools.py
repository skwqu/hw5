import json
from pathlib import Path
from typing import Literal

DATA = json.loads(Path(__file__).with_name("programs.json").read_text(encoding="utf-8"))


def search_programs(
    scores: dict[str, int],
    directions: list[str] | None = None,
    cities: list[str] | None = None,
    funding: Literal["budget", "paid", "both"] = "both",
    individual_achievements: int = 0,
) -> dict:
    """Найти программы ВШЭ, подходящие по проходным баллам 2026 года.

    scores: баллы экзаменов, например {"математика": 97, "информатика": 99,
    "русский язык": 98}. Передавай официальные названия в нижнем регистре;
    математика означает профильную математику, иностранный язык — любой допустимый.
    Не выдумывай баллы и не используй базовую математику.
    directions: названия или коды направлений, например ["математика", "информатика"].
    cities: официальные названия городов, например ["Москва", "Санкт-Петербург"].
    funding: budget — бюджет и отдельно «Зелёная волна», paid — платно, both — оба.
    individual_achievements: дополнительные баллы от 0 до 10.
    Если фильтр городов или направлений не задан, искать по всей базе.
    Возвращаются только программы с достигнутыми опубликованными порогами.
    Проходные баллы прошлых лет и «Зелёная волна» не гарантируют поступления.
    """
    if not scores or any(
        type(score) is not int or not 0 <= score <= 100 for score in scores.values()
    ):
        raise ValueError("Укажите целые баллы экзаменов от 0 до 100")
    if (
        type(individual_achievements) is not int
        or not 0 <= individual_achievements <= 10
    ):
        raise ValueError("Индивидуальные достижения: от 0 до 10 баллов")
    if funding not in ("budget", "paid", "both"):
        raise ValueError("Некорректный вид финансирования")

    interests = [d.strip().lower() for d in (directions or []) if d.strip()]
    cities = [city.strip().lower() for city in (cities or []) if city.strip()]
    if "математика" in interests:
        interests += ["01", "математ"]
    if "информатика" in interests:
        interests += [
            "01.03.02",
            "09",
            "10",
            "11.03.02",
            "38.03.05",
            "информат",
            "компьютер",
            "анализ данн",
            "искусственный интеллект",
            "программир",
            "робототех",
            "цифровые технологии",
        ]

    results = []
    for program in DATA["programs"]:
        if cities and program["campus"].lower() not in cities:
            continue
        name = (program["name"] + " " + program["direction_name"]).lower()
        code = program["direction_code"]
        if interests and not any(
            d in name or code == d or code.startswith(d.rstrip(".") + ".")
            for d in interests
        ):
            continue

        exams = {}
        for group in program["exams"]:
            available = [
                s for s in group["subjects"] if scores.get(s, -1) >= group["min_score"]
            ]
            if not available:
                break
            subject = max(available, key=scores.get)
            exams[subject] = scores[subject]
        if len(exams) != len(program["exams"]):
            continue
        total = sum(exams.values()) + individual_achievements

        thresholds = {}
        if funding in ("budget", "both"):
            thresholds["budget"] = program.get("budget_pass_score")
            thresholds["green_wave"] = program.get("green_wave_score")
        if funding in ("paid", "both"):
            thresholds["paid"] = program.get("paid_pass_score")
        passed = {
            mode: {"threshold": score, "margin": total - score}
            for mode, score in thresholds.items()
            if score is not None and total >= score
        }
        if passed:
            results.append(
                {
                    "name": program["name"],
                    "city": program["campus"],
                    "code": code,
                    "your_total": total,
                    "exams": exams,
                    "passed_thresholds": passed,
                    "tuition_per_year": program["tuition_per_year"],
                    "budget_places": program["budget_places"],
                    "program_url": program["program_url"],
                }
            )

    return {
        "university": DATA["meta"]["university"],
        "admission_year": DATA["meta"]["admission_year"],
        "source_date": DATA["meta"]["source_date"],
        "sources": DATA["meta"]["sources"],
        "matches": results,
        "notice": "Сравнение с порогами за 2026 год, а не гарантия зачисления. "
        "«Зелёная волна» — отдельная возможность со своими условиями. "
        "Программы без опубликованного порога не показаны.",
    }
