from datetime import date
from decimal import Decimal
import random
from urllib.parse import quote_plus
from django.db import transaction
from django.utils import timezone
from apps.workouts.models import WorkoutProgram
from .models import (
    ActivityLevel,
    DietPlan,
    DietPreference,
    GenderChoices,
    MemberNutritionProfile,
    NutritionGoal,
)

ACTIVITY_MULTIPLIERS = {
    ActivityLevel.SEDENTARY: 1.2,
    ActivityLevel.LIGHT: 1.375,
    ActivityLevel.MODERATE: 1.55,
    ActivityLevel.ACTIVE: 1.725,
    ActivityLevel.ATHLETE: 1.9,
}

GOAL_CALORIE_DELTA = {
    NutritionGoal.FAT_LOSS: -450,
    NutritionGoal.MUSCLE_GAIN: 300,
    NutritionGoal.MAINTENANCE: 0,
    NutritionGoal.PERFORMANCE: 200,
}

GOAL_LABELS = {
    NutritionGoal.FAT_LOSS: "Yağ Yakımı Planı",
    NutritionGoal.MUSCLE_GAIN: "Kas Gelişimi Planı",
    NutritionGoal.MAINTENANCE: "Form Koruma Planı",
    NutritionGoal.PERFORMANCE: "Performans Planı",
}

MEAL_TEMPLATES = {
    DietPreference.STANDARD: [
        {"slot": "Kahvaltı", "name": "Yulaf ezmesi, haşlanmış yumurta ve yeşillik", "tags": ["yumurta", "yulaf"]},
        {"slot": "Öğle", "name": "Izgara tavuk göğsü, basmati pirinç ve mevsim salata", "tags": ["tavuk"]},
        {"slot": "Ara Öğün", "name": "Yoğurt, yaban mersini ve çiğ badem", "tags": ["süt", "laktoz", "badem"]},
        {"slot": "Akşam", "name": "Izgara somon veya hindi, haşlanmış sebze ve kinoa", "tags": ["balık"]},
    ],
    DietPreference.HIGH_PROTEIN: [
        {"slot": "Kahvaltı", "name": "3 yumurta beyazlı omlet, lor peyniri ve tam buğday ekmek", "tags": ["yumurta", "süt", "laktoz"]},
        {"slot": "Öğle", "name": "200g ızgara dana/tavuk, bulgur pilavı ve köz sebze", "tags": ["et", "tavuk"]},
        {"slot": "Ara Öğün", "name": "Süzme yoğurt ve chia tohumu + fıstık ezmesi", "tags": ["süt", "laktoz", "fıstık"]},
        {"slot": "Akşam", "name": "Fırın hindi göğsü, brokoli ve tatlı patates", "tags": ["tavuk"]},
    ],
    DietPreference.VEGETARIAN: [
        {"slot": "Kahvaltı", "name": "Menemen, tam buğday ekmeği ve avokado", "tags": ["yumurta"]},
        {"slot": "Öğle", "name": "Mercimek köftesi, kinoa salatası ve yoğurt", "tags": ["süt", "laktoz"]},
        {"slot": "Ara Öğün", "name": "Kefir, muz ve ceviz içi", "tags": ["süt", "laktoz", "ceviz"]},
        {"slot": "Akşam", "name": "Sebzeli tofu veya peynirli fırın kabak, esmer pirinç", "tags": ["süt", "laktoz", "soya"]},
    ],
    DietPreference.VEGAN: [
        {"slot": "Kahvaltı", "name": "Bitkisel sütlü yulaf lapası, keten tohumu ve muz", "tags": ["yulaf"]},
        {"slot": "Öğle", "name": "Nohut ve kinoa bowl, tahin soslu yeşillik", "tags": ["susam"]},
        {"slot": "Ara Öğün", "name": "Kavrulmuş leblebi, elma ve fıstık ezmesi", "tags": ["fıstık"]},
        {"slot": "Akşam", "name": "Kırmızı mercimek yemeği, esmer pirinç ve buharda brokoli", "tags": []},
    ],
    DietPreference.LOW_CARB: [
        {"slot": "Kahvaltı", "name": "Avokadolu poşe yumurta ve roka salatası", "tags": ["yumurta"]},
        {"slot": "Öğle", "name": "Izgara bonfile veya tavuk, zeytinyağlı kabak spagetti", "tags": ["et", "tavuk"]},
        {"slot": "Ara Öğün", "name": "Salatalık, zeytin ve ceviz", "tags": ["ceviz"]},
        {"slot": "Akşam", "name": "Fırın levrek, kuşkonmaz ve limonlu yeşil salata", "tags": ["balık"]},
    ],
}

SAFE_FALLBACK_MEALS = {
    "Kahvaltı": "Karabuğday gevreği, avokado ve taze mevsim yeşillikleri",
    "Öğle": "Zeytinyağlı yeşil mercimek salatası ve fırın sebzeler",
    "Ara Öğün": "Taze elma ve kabak çekirdeği",
    "Akşam": "Fırın sebzeli kinoa tabağı ve taze nane salatası",
}


def compute_nutrition_targets(profile: MemberNutritionProfile) -> dict:
    """Computes daily calories, macros, and water intake using Mifflin-St Jeor."""
    weight = float(profile.weight_kg)
    height = float(profile.height_cm)
    age = int(profile.age)

    bmr = (10.0 * weight) + (6.25 * height) - (5.0 * age)
    bmr += 5.0 if profile.gender == GenderChoices.MALE else -161.0

    multiplier = ACTIVITY_MULTIPLIERS.get(profile.activity_level, 1.55)
    tdee = bmr * multiplier
    delta = GOAL_CALORIE_DELTA.get(profile.goal, 0)
    daily_calories = max(1200, int(round(tdee + delta)))

    # Macro split based on goal & diet preference
    if profile.diet_preference == DietPreference.LOW_CARB:
        p_ratio, f_ratio, c_ratio = 0.35, 0.45, 0.20
    elif profile.goal in (NutritionGoal.MUSCLE_GAIN, NutritionGoal.FAT_LOSS) or profile.diet_preference == DietPreference.HIGH_PROTEIN:
        p_ratio, f_ratio, c_ratio = 0.32, 0.28, 0.40
    else:
        p_ratio, f_ratio, c_ratio = 0.25, 0.30, 0.45

    protein_g = int(round((daily_calories * p_ratio) / 4.0))
    fat_g = int(round((daily_calories * f_ratio) / 9.0))
    carbs_g = int(round((daily_calories * c_ratio) / 4.0))
    water_liters = Decimal(str(round(max(1.5, weight * 0.035), 1)))

    return {
        "daily_calories": daily_calories,
        "protein_g": protein_g,
        "carbs_g": carbs_g,
        "fat_g": fat_g,
        "water_liters": water_liters,
    }


def build_youtube_recipe_link(meal_name: str) -> dict:
    """Returns a popularity-sorted YouTube recipe search URL for a meal."""
    query = f"{meal_name} sağlıklı fit tarif"
    # sp=CAM%3D sorts YouTube search results by popularity / view count
    url = f"https://www.youtube.com/results?search_query={quote_plus(query)}&sp=CAM%253D"
    return {"youtube_query": query, "youtube_url": url}


def build_personalized_meals(profile: MemberNutritionProfile, daily_calories: int) -> list[dict]:
    """Selects preference-matched meals and substitutes any allergen-containing items."""
    allergen_tokens = [
        tok.strip().lower() for tok in profile.allergies.split(",") if tok.strip()
    ]
    base_meals = MEAL_TEMPLATES.get(profile.diet_preference, MEAL_TEMPLATES[DietPreference.STANDARD])
    calorie_weights = [0.25, 0.35, 0.15, 0.25]

    result = []
    for meal, ratio in zip(base_meals, calorie_weights):
        name = meal["name"]
        tags = [t.lower() for t in meal["tags"]]
        has_allergen = any(
            alg in name.lower() or any(alg in tag for tag in tags)
            for alg in allergen_tokens
        )
        if has_allergen:
            name = SAFE_FALLBACK_MEALS[meal["slot"]]

        yt = build_youtube_recipe_link(name)
        result.append(
            {
                "slot": meal["slot"],
                "name": name,
                "target_calories": int(round(daily_calories * ratio)),
                **yt,
            }
        )
    return result


@transaction.atomic
def generate_diet_plan(*, tenant, profile: MemberNutritionProfile) -> DietPlan:
    """Deactivates previous plans and creates a new personalized DietPlan."""
    DietPlan.objects.filter(tenant=tenant, member=profile.member, is_active=True).update(
        is_active=False
    )
    targets = compute_nutrition_targets(profile)
    meals = build_personalized_meals(profile, targets["daily_calories"])
    title = f"{GOAL_LABELS.get(profile.goal, 'Kişisel Plan')} ({profile.get_diet_preference_display()})"

    return DietPlan.objects.create(
        tenant=tenant,
        member=profile.member,
        title=title,
        daily_calories=targets["daily_calories"],
        protein_g=targets["protein_g"],
        carbs_g=targets["carbs_g"],
        fat_g=targets["fat_g"],
        water_liters=targets["water_liters"],
        meals=meals,
        is_active=True,
    )


WORKOUT_DAY_MENU_OPTIONS = {
    "Kahvaltı": {
        DietPreference.STANDARD: [
            {"name": "Yulaf ezmesi, haşlanmış yumurta ve yeşillik", "tags": ["yumurta", "yulaf"]},
            {"name": "Tam buğday tost, beyaz peynir ve domates-salatalık", "tags": ["süt", "laktoz"]},
            {"name": "2 göz yumurta, avokado dilimleri ve ekşi mayalı ekmek", "tags": ["yumurta"]},
            {"name": "Lor peynirli yulaf krep, ceviz ve taze çilek", "tags": ["süt", "laktoz", "yulaf", "ceviz"]},
            {"name": "Menemen, zeytin ve tam tahıllı 2 dilim ekmek", "tags": ["yumurta"]},
            {"name": "Süzme yoğurt, granola, chia tohumu ve muz", "tags": ["süt", "laktoz"]},
        ],
        DietPreference.HIGH_PROTEIN: [
            {"name": "3 yumurta beyazlı omlet, lor peyniri ve tam buğday ekmek", "tags": ["yumurta", "süt", "laktoz"]},
            {"name": "Proteinli yulaf lapası, chia tohumu ve yaban mersini", "tags": ["yulaf", "süt"]},
            {"name": "Hindi fümeli 3 yumurtalı omlet ve roka salatası", "tags": ["yumurta", "tavuk"]},
            {"name": "150g lor peyniri, 2 haşlanmış yumurta, avokado ve karabuğday", "tags": ["yumurta", "süt", "laktoz"]},
            {"name": "Yüksek proteinli pankek, süzme yoğurt ve badem", "tags": ["süt", "laktoz", "badem"]},
            {"name": "Ton balıklı tam tahıllı kahvaltı wrap ve yeşillik", "tags": ["balık"]},
        ],
        DietPreference.VEGETARIAN: [
            {"name": "Sebzeli menemen, avokado ve tam tahıllı ekmek", "tags": ["yumurta"]},
            {"name": "Lor peynirli krep, ceviz ve taze meyve", "tags": ["süt", "laktoz", "ceviz"]},
            {"name": "Ispanaklı kaşarlı omlet ve zeytin", "tags": ["yumurta", "süt", "laktoz"]},
            {"name": "Kefirli yulaf bowl, kabak çekirdeği ve elma", "tags": ["süt", "laktoz", "yulaf"]},
            {"name": "Hellim peynirli tam buğday tost ve roka", "tags": ["süt", "laktoz"]},
            {"name": "Poşe yumurta, humus ve tam buğday ekmek", "tags": ["yumurta", "susam"]},
        ],
        DietPreference.VEGAN: [
            {"name": "Bitkisel sütlü yulaf lapası, keten tohumu ve muz", "tags": ["yulaf"]},
            {"name": "Avokadolu tam buğday tost ve tofu scramble", "tags": ["soya"]},
            {"name": "Chia puding (badem sütü ile), yaban mersini ve ceviz", "tags": ["badem", "ceviz"]},
            {"name": "Nohut unlu sebzeli krep ve humus", "tags": ["susam"]},
            {"name": "Fıstık ezmeli muzlu karabuğday krep", "tags": ["fıstık"]},
            {"name": "Zeytin ezmeli tam tahıllı sandviç ve bol yeşillik", "tags": []},
        ],
        DietPreference.LOW_CARB: [
            {"name": "Avokadolu poşe yumurta ve roka salatası", "tags": ["yumurta"]},
            {"name": "Ispanaklı kaşarlı omlet ve zeytin", "tags": ["yumurta", "süt", "laktoz"]},
            {"name": "Somon fümeli 2 haşlanmış yumurta ve salatalık", "tags": ["balık", "yumurta"]},
            {"name": "Mantarlı 3 yumurtalı omlet ve ceviz", "tags": ["yumurta", "ceviz"]},
            {"name": "Peynir tabağı, zeytin, ceviz ve taze biber", "tags": ["süt", "laktoz", "ceviz"]},
            {"name": "Avokado içinde fırınlanmış yumurta ve dereotu", "tags": ["yumurta"]},
        ],
    },
    "Öğle": {
        DietPreference.STANDARD: [
            {"name": "Izgara tavuk göğsü, basmati pirinç ve mevsim salata", "tags": ["tavuk"]},
            {"name": "Fırın somon, kinoa ve buharda brokoli", "tags": ["balık"]},
            {"name": "Izgara köfte, bulgur pilavı ve cacık", "tags": ["et", "süt", "laktoz"]},
            {"name": "Zeytinyağlı ton balıklı makarna salatası", "tags": ["balık"]},
            {"name": "Tavuklu sebzeli kinoa bowl ve avokado", "tags": ["tavuk"]},
            {"name": "Fırın hindi baget, tatlı patates ve yeşil salata", "tags": ["tavuk"]},
        ],
        DietPreference.HIGH_PROTEIN: [
            {"name": "200g ızgara dana bonfile, bulgur pilavı ve köz biber", "tags": ["et"]},
            {"name": "Izgara hindi göğsü, tatlı patates püresi ve roka", "tags": ["tavuk"]},
            {"name": "200g tavuk göğsü, esmer pirinç ve buharda fasulye", "tags": ["tavuk"]},
            {"name": "Izgara somon, siyah mercimek salatası ve limon", "tags": ["balık"]},
            {"name": "Tavuk şiş, kinoa tabağı ve süzme yoğurt", "tags": ["tavuk", "süt", "laktoz"]},
            {"name": "200g ton balığı, haşlanmış yumurta ve yeşil fasulye", "tags": ["balık", "yumurta"]},
        ],
        DietPreference.VEGETARIAN: [
            {"name": "Mercimek köftesi, kinoa salatası ve süzme yoğurt", "tags": ["süt", "laktoz"]},
            {"name": "Nohutlu sebze sote, esmer pirinç ve cacık", "tags": ["süt", "laktoz"]},
            {"name": "Peynirli sebzeli fırın makarna ve yeşil salata", "tags": ["süt", "laktoz"]},
            {"name": "Falafel, humus, tabule ve ayran", "tags": ["süt", "laktoz", "susam"]},
            {"name": "Ispanaklı lor böreği (tam buğday) ve kefir", "tags": ["süt", "laktoz"]},
            {"name": "Barbunya pilaki, bulgur pilavı ve roka salatası", "tags": []},
        ],
        DietPreference.VEGAN: [
            {"name": "Nohut & kinoa power bowl, tahin-limon soslu yeşillik", "tags": ["susam"]},
            {"name": "Kırmızı mercimek ve sebzeli esmer pirinç tabağı", "tags": []},
            {"name": "Fırın tofu, tatlı patates ve avokadolu salata", "tags": ["soya"]},
            {"name": "Zeytinyağlı barbunya, bulgur pilavı ve semizotu", "tags": []},
            {"name": "Meksika fasulyeli kinoa wrap ve guacamole", "tags": []},
            {"name": "Mercimek makarnası, domates sos ve fesleğen", "tags": []},
        ],
        DietPreference.LOW_CARB: [
            {"name": "Izgara tavuk, zeytinyağlı kabak spagetti ve avokado", "tags": ["tavuk"]},
            {"name": "Zeytinyağlı ton balıklı bol yeşil salata", "tags": ["balık"]},
            {"name": "Izgara antrikot, mantar sote ve roka", "tags": ["et"]},
            {"name": "Fırın somon, karnabahar pirinci ve limonlu brokoli", "tags": ["balık"]},
            {"name": "Tavuklu Sezar salata (krutonsuz) ve zeytin", "tags": ["tavuk", "süt"]},
            {"name": "Izgara köfte, köz patlıcan salatası ve cacık", "tags": ["et", "süt", "laktoz"]},
        ],
    },
    "Akşam": {
        DietPreference.STANDARD: [
            {"name": "Fırın levrek, haşlanmış tatlı patates ve limonlu salata", "tags": ["balık"]},
            {"name": "Izgara hindi şiş, sebze sote ve yoğurt", "tags": ["tavuk", "süt", "laktoz"]},
            {"name": "Sebzeli tavuk sote ve karabuğday pilavı", "tags": ["tavuk"]},
            {"name": "Fırın çipura, roka-turp salatası ve köz biber", "tags": ["balık"]},
            {"name": "Etli sebze güveç ve cacık", "tags": ["et", "süt", "laktoz"]},
            {"name": "Mercimek çorbası ve ızgara tavuklu mevsim salata", "tags": ["tavuk"]},
        ],
        DietPreference.HIGH_PROTEIN: [
            {"name": "Fırın hindi göğsü, brokoli ve kinoa", "tags": ["tavuk"]},
            {"name": "Izgara somon, kuşkonmaz ve karabuğday", "tags": ["balık"]},
            {"name": "200g ızgara tavuk bonfile, köz sebze ve yoğurt", "tags": ["tavuk", "süt", "laktoz"]},
            {"name": "Fırın levrek, yeşil mercimek salatası ve limon", "tags": ["balık"]},
            {"name": "Yağsız dana biftek, buharda karnabahar ve roka", "tags": ["et"]},
            {"name": "Hindi kıymalı kabak sandal ve süzme yoğurt", "tags": ["tavuk", "süt", "laktoz"]},
        ],
        DietPreference.VEGETARIAN: [
            {"name": "Fırın sebzeli peynirli kabak sandal ve kinoa", "tags": ["süt", "laktoz"]},
            {"name": "Mercimek çorbası ve avokadolu tam tahıllı salata", "tags": []},
            {"name": "Mantarlı sebzeli omlet ve yeşil salata", "tags": ["yumurta"]},
            {"name": "Zeytinyağlı enginar, kinoa ve yoğurt", "tags": ["süt", "laktoz"]},
            {"name": "Peynirli sebzeli kinoa köftesi ve roka", "tags": ["süt", "laktoz"]},
            {"name": "Nohutlu ıspanak yemeği ve tam buğday ekmek", "tags": []},
        ],
        DietPreference.VEGAN: [
            {"name": "Buharda brokoli, fırın tatlı patates ve baharatlı nohut", "tags": []},
            {"name": "Sebzeli kırmızı mercimek tabağı ve semizotu salatası", "tags": []},
            {"name": "Fırın karnabahar, humus ve kinoa salatası", "tags": ["susam"]},
            {"name": "Zeytinyağlı taze fasulye ve esmer pirinç", "tags": []},
            {"name": "Sebzeli tofu sote ve karabuğday", "tags": ["soya"]},
            {"name": "Balkabağı çorbası ve nohutlu roka salatası", "tags": []},
        ],
        DietPreference.LOW_CARB: [
            {"name": "Fırın levrek, zeytinyağlı kuşkonmaz ve roka", "tags": ["balık"]},
            {"name": "Izgara köfte, közlenmiş patlıcan ve yeşil salata", "tags": ["et"]},
            {"name": "Tavuklu mantarlı kremasız sote ve brokoli", "tags": ["tavuk"]},
            {"name": "Izgara somon, avokado ve ıspanak salatası", "tags": ["balık"]},
            {"name": "Fırın hindi göğsü, kabak sote ve zeytin", "tags": ["tavuk"]},
            {"name": "Kıymalı ıspanak ve süzme yoğurt", "tags": ["et", "süt", "laktoz"]},
        ],
    },
}


def suggest_meal_for_slot(
    *,
    tenant,
    member,
    meal_slot: str = "Akşam",
    target_date: date | None = None,
    exclude_names: list[str] | None = None,
) -> dict:
    """Suggests workout-program-aware, allergen-safe menus for 'Bu öğlen/akşam ne yesem?'."""
    today = target_date or timezone.now().date()
    iso_day = today.isoweekday()

    profile, _ = MemberNutritionProfile.objects.get_or_create(
        tenant=tenant, member=member
    )
    active_plan = DietPlan.objects.filter(tenant=tenant, member=member, is_active=True).first()
    daily_calories = active_plan.daily_calories if active_plan else compute_nutrition_targets(profile)["daily_calories"]

    # Check member's active workout program for today's training context
    active_program = (
        WorkoutProgram.objects.prefetch_related("items__exercise")
        .filter(tenant=tenant, member=member, is_active=True)
        .first()
    )
    today_items = (
        [it for it in active_program.items.all() if it.day_of_week == iso_day]
        if active_program
        else []
    )
    is_training_day = len(today_items) > 0

    slot_ratio = 0.25 if meal_slot == "Kahvaltı" else (0.35 if meal_slot == "Öğle" else 0.25)
    slot_calories = int(round(daily_calories * slot_ratio * (1.05 if is_training_day else 0.95)))

    allergen_tokens = [tok.strip().lower() for tok in profile.allergies.split(",") if tok.strip()]
    slot_key = meal_slot if meal_slot in WORKOUT_DAY_MENU_OPTIONS else "Akşam"
    candidates = WORKOUT_DAY_MENU_OPTIONS[slot_key].get(
        profile.diet_preference, WORKOUT_DAY_MENU_OPTIONS[slot_key][DietPreference.STANDARD]
    )

    safe_pool = []
    for item in candidates:
        name = item["name"]
        tags = [t.lower() for t in item["tags"]]
        if any(alg in name.lower() or any(alg in tag for tag in tags) for alg in allergen_tokens):
            name = SAFE_FALLBACK_MEALS[slot_key]
        if name not in safe_pool:
            safe_pool.append(name)

    excluded = set(exclude_names or [])
    fresh_pool = [n for n in safe_pool if n not in excluded]
    pick_from = fresh_pool if len(fresh_pool) >= 2 else safe_pool
    chosen_names = random.sample(pick_from, k=min(2, len(pick_from)))

    suggestions = []
    for name in chosen_names:
        yt = build_youtube_recipe_link(name)
        suggestions.append({"name": name, "estimated_calories": slot_calories, **yt})

    if is_training_day:
        exercises_str = ", ".join(it.exercise.name for it in today_items[:3])
        context_note = (
            f"Bugün '{active_program.title}' programınızda antrenman günü ({exercises_str}); "
            "toparlanmayı destekleyen protein ve dengeli karbonhidrat menüleri seçildi."
        )
    else:
        context_note = (
            "Bugün dinlenme günü veya tanımlı antrenman yok; "
            "lif ve protein ağırlıklı dengeli menüler önerildi."
        )

    return {
        "meal_slot": meal_slot,
        "date": today.isoformat(),
        "is_training_day": is_training_day,
        "context_note": context_note,
        "target_calories": slot_calories,
        "suggestions": suggestions,
        "disclaimer": "Bu öneriler genel fitness hedefleri içindir; tıbbi beslenme tedavisi yerine geçmez.",
    }


@transaction.atomic
def select_meal_for_plan(
    *,
    tenant,
    member,
    meal_slot: str,
    meal_name: str,
    estimated_calories: int | None = None,
) -> DietPlan:
    """Applies the member's chosen meal to their active DietPlan (creating one if needed)."""
    profile, _ = MemberNutritionProfile.objects.get_or_create(tenant=tenant, member=member)
    plan = DietPlan.objects.filter(tenant=tenant, member=member, is_active=True).first()
    if not plan:
        plan = generate_diet_plan(tenant=tenant, profile=profile)

    yt = build_youtube_recipe_link(meal_name)
    updated_meals = []
    replaced = False
    for m in plan.meals:
        if m.get("slot") == meal_slot:
            updated_meals.append(
                {
                    "slot": meal_slot,
                    "name": meal_name,
                    "target_calories": estimated_calories or m.get("target_calories", 500),
                    **yt,
                }
            )
            replaced = True
        else:
            updated_meals.append(m)

    if not replaced:
        updated_meals.append(
            {
                "slot": meal_slot,
                "name": meal_name,
                "target_calories": estimated_calories or 500,
                **yt,
            }
        )

    plan.meals = updated_meals
    plan.save(update_fields=["meals", "updated_at"])
    return plan
