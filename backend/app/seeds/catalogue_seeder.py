"""GutGuard Mobile — Indian Food Catalogue Seeder.

Seeds standard reference categories, 100+ Indian & South Indian foods,
regional transliterations / aliases (including Tamil names), and system roles.
Fully idempotent: safe to execute multiple times without duplicates.
"""
from typing import Dict, List, Tuple, Any
from ..extensions import db
from ..models import Role, FoodCategory, FoodCatalogue, FoodAlias


def _norm(text: str) -> str:
    """Normalize string for lookup."""
    return text.lower().strip()


CATEGORIES_DATA: List[Tuple[str, str, int]] = [
    ("South Indian Breakfast", "Traditional morning staples: idli, dosa, upma, pongal, appam, vadai", 1),
    ("Rice Varieties", "Traditional flavored rices, pulaos, biryanis, and plain steamed rice", 2),
    ("Breads & Tiffin", "Chapatis, rotis, parottas, puris, and evening tiffin specialties", 3),
    ("Dals, Sambar & Curries", "Lentil gravies, sambar, rasam, kootu, poriyal, paneer, and vegetable curries", 4),
    ("Snacks & Street Food", "Crispy bajjis, bondas, samosas, sundal, murukku, chaat, and puffs", 5),
    ("Beverages", "Filter coffee, masala tea, buttermilk, tender coconut, lassi, fresh juices", 6),
    ("Fresh Fruits", "Natural whole fruits commonly available on college campuses", 7),
    ("Hostel & Canteen Bites", "Quick hostel snacks: sandwiches, eggs, noodles, canteen combo plates", 8),
    ("Sweets & Traditional Desserts", "Payasam, halwa, kesari, ladoo, sweet pongal, traditional sweets", 9),
]

# Food item format: (name, category_name, region, is_vegetarian, [aliases])
FOODS_DATA: List[Tuple[str, str, str, bool, List[str]]] = [
    # ── South Indian Breakfast (18) ──
    ("Idli", "South Indian Breakfast", "South Indian", True, ["Idly", "Steamed Idli", "இட்லி"]),
    ("Dosa", "South Indian Breakfast", "South Indian", True, ["Dosai", "Plain Dosa", "Sada Dosa", "தோசை"]),
    ("Masala Dosa", "South Indian Breakfast", "South Indian", True, ["Masale Dosa", "மசால் தோசை"]),
    ("Ghee Roast Dosa", "South Indian Breakfast", "South Indian", True, ["Ghee Roast", "நெய் ரோஸ்ட்"]),
    ("Rava Dosa", "South Indian Breakfast", "South Indian", True, ["Sooji Dosa", "ரவா தோசை"]),
    ("Onion Uttapam", "South Indian Breakfast", "South Indian", True, ["Uthappam", "Oothappam", "வெங்காய ஊத்தப்பம்"]),
    ("Ven Pongal", "South Indian Breakfast", "South Indian", True, ["Khara Pongal", "Ghee Pongal", "Pongal", "வெண் பொங்கல்"]),
    ("Medu Vada", "South Indian Breakfast", "South Indian", True, ["Ulundu Vadai", "Medu Vadai", "Vadai", "உளுந்து வடை"]),
    ("Rava Upma", "South Indian Breakfast", "South Indian", True, ["Upma", "Uppuma", "Sooji Upma", "உப்மா"]),
    ("Semiya Upma", "South Indian Breakfast", "South Indian", True, ["Vermicelli Upma", "சேமியா உப்மா"]),
    ("Appam", "South Indian Breakfast", "South Indian", True, ["Aappam", "Palappam", "Hoppers", "ஆப்பம்"]),
    ("Idiyappam", "South Indian Breakfast", "South Indian", True, ["String Hoppers", "Nool Puttu", "இடியாப்பம்"]),
    ("Puttu", "South Indian Breakfast", "South Indian", True, ["Rice Puttu", "Kadala Puttu", "புட்டு"]),
    ("Poori Masala", "South Indian Breakfast", "South Indian", True, ["Puri Bhaji", "Poori Kilangu", "பூரி"]),
    ("Pesarattu", "South Indian Breakfast", "South Indian", True, ["Green Gram Dosa", "Moong Dal Dosa"]),
    ("Adai", "South Indian Breakfast", "South Indian", True, ["Adai Dosa", "Mixed Lentil Dosa", "அடை"]),
    ("Ragi Dosa", "South Indian Breakfast", "South Indian", True, ["Finger Millet Dosa", "கேழ்வரகு தோசை"]),
    ("Wheat Dosa", "South Indian Breakfast", "South Indian", True, ["Godhumai Dosai", "கோோதுமை தோசை"]),

    # ── Rice Varieties (16) ──
    ("Steamed Rice", "Rice Varieties", "Pan-India", True, ["Plain Rice", "Boiled Rice", "White Rice", "சாதம்"]),
    ("Curd Rice", "Rice Varieties", "South Indian", True, ["Thayir Sadam", "Daddojanam", "Bagala Bath", "தயிர் சாதம்"]),
    ("Sambar Rice", "Rice Varieties", "South Indian", True, ["Sambar Sadam", "Bisibelebath", "சாம்பார் சாதம்"]),
    ("Rasam Rice", "Rice Varieties", "South Indian", True, ["Rasam Sadam", "Saaru Rice", "ரசம் சாதம்"]),
    ("Lemon Rice", "Rice Varieties", "South Indian", True, ["Elumichai Sadam", "Chitranna", "எலுமிச்சை சாதம்"]),
    ("Tamarind Rice", "Rice Varieties", "South Indian", True, ["Puliyodharai", "Pulihora", "Puliyogare", "புளியோதரை"]),
    ("Tomato Rice", "Rice Varieties", "South Indian", True, ["Thakkali Sadam", "Tomato Pulao", "தக்காளி சாதம்"]),
    ("Coconut Rice", "Rice Varieties", "South Indian", True, ["Thengai Sadam", "தேங்காய் சாதம்"]),
    ("Jeera Rice", "Rice Varieties", "North Indian", True, ["Cumin Rice", "சீரக சாதம்"]),
    ("Ghee Rice", "Rice Varieties", "South Indian", True, ["Nei Sadam", "நெய் சாதம்"]),
    ("Vegetable Biryani", "Rice Varieties", "Pan-India", True, ["Veg Biryani", " காய்கறி பிரியாணி"]),
    ("Vegetable Pulao", "Rice Varieties", "Pan-India", True, ["Veg Pulao", "Pilaf", "புலாவ்"]),
    ("Khichdi", "Rice Varieties", "Pan-India", True, ["Moong Dal Khichdi", "கிச்சடி"]),
    ("Chicken Biryani", "Rice Varieties", "Pan-India", False, ["Kozhi Biryani", "சிக்கன் பிரியாணி"]),
    ("Egg Biryani", "Rice Varieties", "Pan-India", False, ["Muttai Biryani", "முட்டை பிரியாணி"]),
    ("Mutton Biryani", "Rice Varieties", "Pan-India", False, ["ஆட்டுக்கறி பிரியாணி"]),

    # ── Breads & Tiffin (12) ──
    ("Chapati", "Breads & Tiffin", "Pan-India", True, ["Chappathi", "Roti", "Phulka", "சப்பாத்தி"]),
    ("Phulka", "Breads & Tiffin", "North Indian", True, ["Oil-free Roti"]),
    ("Parotta", "Breads & Tiffin", "South Indian", True, ["Malabar Parotta", "Kerala Parotta", "பரோட்டா"]),
    ("Kothu Parotta", "Breads & Tiffin", "South Indian", False, ["Egg Kothu Parotta", "கொத்து பரோட்டா"]),
    ("Veg Kothu Parotta", "Breads & Tiffin", "South Indian", True, ["வெஜ் கொத்து பரோட்டா"]),
    ("Aloo Paratha", "Breads & Tiffin", "North Indian", True, ["Potato Paratha", "ஆலூ பராத்தா"]),
    ("Plain Paratha", "Breads & Tiffin", "North Indian", True, ["Parantha"]),
    ("Paneer Paratha", "Breads & Tiffin", "North Indian", True, ["பன்னீர் பராத்தா"]),
    ("Naan", "Breads & Tiffin", "North Indian", True, ["Butter Naan", "Tandoori Naan"]),
    ("Bhatura", "Breads & Tiffin", "North Indian", True, ["Batura", "Chole Bhature Bread"]),
    ("Rumali Roti", "Breads & Tiffin", "North Indian", True, ["Mande Roti"]),
    ("Veechu Parotta", "Breads & Tiffin", "South Indian", True, ["வீச்சு பரோட்டா"]),

    # ── Dals, Sambar & Curries (18) ──
    ("Sambar", "Dals, Sambar & Curries", "South Indian", True, ["Drumstick Sambar", " சாம்பார்"]),
    ("Rasam", "Dals, Sambar & Curries", "South Indian", True, ["Tomato Rasam", "Pepper Rasam", "ரசம்"]),
    ("Dal Tadka", "Dals, Sambar & Curries", "Pan-India", True, ["Yellow Dal", "Toor Dal Fry"]),
    ("Dal Makhani", "Dals, Sambar & Curries", "North Indian", True, ["Black Lentil Curry"]),
    ("Chole Masala", "Dals, Sambar & Curries", "North Indian", True, ["Chana Masala", "Chickpea Curry", "கொண்டைக்கடலை மசால்"]),
    ("Rajma", "Dals, Sambar & Curries", "North Indian", True, ["Kidney Bean Curry", "ராஜ்மா"]),
    ("Paneer Butter Masala", "Dals, Sambar & Curries", "North Indian", True, ["Paneer Makhani"]),
    ("Palak Paneer", "Dals, Sambar & Curries", "North Indian", True, ["Spinach Paneer"]),
    ("Aloo Gobi", "Dals, Sambar & Curries", "North Indian", True, ["Potato Cauliflower Curry"]),
    ("Mor Kulambu", "Dals, Sambar & Curries", "South Indian", True, ["Moru Curry", "Buttermilk Curry", "மோர் குழம்பு"]),
    ("Vatha Kulambu", "Dals, Sambar & Curries", "South Indian", True, ["Sundakkai Vatha Kulambu", "வத்தக்குழம்பு"]),
    ("Kara Kulambu", "Dals, Sambar & Curries", "South Indian", True, ["Poondu Kara Kulambu", "காரக்குழம்பு"]),
    ("Aviyal", "Dals, Sambar & Curries", "South Indian", True, ["Avial", "Mixed Vegetable Aviyal", "அவியல்"]),
    ("Vegetable Kootu", "Dals, Sambar & Curries", "South Indian", True, ["Chow Chow Kootu", "Cabbage Kootu", "கூட்டு"]),
    ("Beans Poriyal", "Dals, Sambar & Curries", "South Indian", True, ["Green Beans Stir Fry", "பீன்ஸ் பொரியல்"]),
    ("Cabbage Poriyal", "Dals, Sambar & Curries", "South Indian", True, ["Muttaikose Poriyal", "முட்டைக்கோஸ் பொரியல்"]),
    ("Potato Podimas", "Dals, Sambar & Curries", "South Indian", True, ["Urulaikilangu Podimas", "உருளைக்கிழங்கு பொடிமாஸ்"]),
    ("Chicken Curry", "Dals, Sambar & Curries", "Pan-India", False, ["Kozhi Kulambu", "சிக்கன் குழம்பு"]),

    # ── Snacks & Street Food (16) ──
    ("Chana Sundal", "Snacks & Street Food", "South Indian", True, ["Kondakadalai Sundal", "White Chana Sundal", "சுண்டல்"]),
    ("Masala Vada", "Snacks & Street Food", "South Indian", True, ["Paruppu Vadai", "Aama Vadai", "பருப்பு வடை"]),
    ("Onion Bajji", "Snacks & Street Food", "South Indian", True, ["Vengaya Bajji", "Onion Pakoda", "வெங்காய பஜ்ஜி"]),
    ("Potato Bajji", "Snacks & Street Food", "South Indian", True, ["Urulaikilangu Bajji", "Aloo Bajji", "உருளைக்கிழங்கு பஜ்ஜி"]),
    ("Banana Bajji", "Snacks & Street Food", "South Indian", True, ["Vazhaikkai Bajji", "Plantain Fritters", "வாழைக்காய் பஜ்ஜி"]),
    ("Mirchi Bajji", "Snacks & Street Food", "South Indian", True, ["Milagai Bajji", "Chilli Bajji", "மிளகாய் பஜ்ஜி"]),
    ("Bonda", "Snacks & Street Food", "South Indian", True, ["Aloo Bonda", "Urulaikilangu Bonda", "போண்டா"]),
    ("Samosa", "Snacks & Street Food", "Pan-India", True, ["Veg Samosa", "Aloo Samosa", "சமோசா"]),
    ("Pani Puri", "Snacks & Street Food", "Pan-India", True, ["Golgappa", "Puchka", "பானி பூரி"]),
    ("Bhel Puri", "Snacks & Street Food", "Pan-India", True, ["Bhelpuri", "பேல் பூரி"]),
    ("Murukku", "Snacks & Street Food", "South Indian", True, ["Chakli", "Kai Murukku", "முறுக்கு"]),
    ("Madras Mixture", "Snacks & Street Food", "South Indian", True, ["Spicy Mixture", "மிக்ஸர்"]),
    ("Vegetable Cutlet", "Snacks & Street Food", "Pan-India", True, ["Veg Cutlet", "கட்லெட்"]),
    ("Veg Puff", "Snacks & Street Food", "Pan-India", True, ["Curry Puff", "வெஜ் பஃப்"]),
    ("Egg Puff", "Snacks & Street Food", "Pan-India", False, ["முட்டை பஃப்"]),
    ("Papad", "Snacks & Street Food", "Pan-India", True, ["Pappad", "Appalam", "அப்பளம்"]),

    # ── Beverages (12) ──
    ("Filter Coffee", "Beverages", "South Indian", True, ["Kaapi", "Madras Filter Coffee", "Degree Coffee", "பில்டர் காபி"]),
    ("Masala Tea", "Beverages", "Pan-India", True, ["Masala Chai", "Chai", "மசாலா டீ"]),
    ("Ginger Tea", "Beverages", "Pan-India", True, ["Inji Tea", "Adrak Chai", "இஞ்சி டீ"]),
    ("Black Tea", "Beverages", "Pan-India", True, ["Lemon Tea", "ப்ளாக் டீ"]),
    ("Plain Milk", "Beverages", "Pan-India", True, ["Warm Milk", "Cow Milk", "பால்"]),
    ("Buttermilk", "Beverages", "South Indian", True, ["Mor", "Moru", "Neer Mor", "Chaas", "மோர்"]),
    ("Tender Coconut Water", "Beverages", "South Indian", True, ["Elaneer", "Nariyal Pani", "இளநீர்"]),
    ("Badam Milk", "Beverages", "Pan-India", True, ["Almond Milk", "பாதாம் பால்"]),
    ("Lemon Juice", "Beverages", "Pan-India", True, ["Nimbu Pani", "Fresh Lime Soda", "எலுமிச்சை சாறு"]),
    ("Sweet Lassi", "Beverages", "North Indian", True, ["Lassi", "லஸ்ஸி"]),
    ("Rose Milk", "Beverages", "South Indian", True, ["ரோஸ் மில்க்"]),
    ("Fresh Sugarcane Juice", "Beverages", "Pan-India", True, ["Karumbu Charu", "கரும்புச்சாறு"]),

    # ── Fresh Fruits (10) ──
    ("Banana", "Fresh Fruits", "Pan-India", True, ["Robusta Banana", "Poovan", "வாழைப்பழம்"]),
    ("Apple", "Fresh Fruits", "Pan-India", True, ["Red Apple", "ஆப்பிள்"]),
    ("Papaya", "Fresh Fruits", "Pan-India", True, ["Ripe Papaya", "பப்பாளி"]),
    ("Guava", "Fresh Fruits", "Pan-India", True, ["Koyyaka", "கொய்யாப்பழம்"]),
    ("Orange", "Fresh Fruits", "Pan-India", True, ["Citrus Orange", "ஆரஞ்சு"]),
    ("Watermelon", "Fresh Fruits", "Pan-India", True, ["Tharpoosani", "தர்பூசணி"]),
    ("Pomegranate", "Fresh Fruits", "Pan-India", True, ["Anar", "Madhulai", "மாதுளை"]),
    ("Grapes", "Fresh Fruits", "Pan-India", True, ["Green Grapes", "Black Grapes", "திராட்சை"]),
    ("Mango", "Fresh Fruits", "Pan-India", True, ["Alphonso Mango", "Mambazham", "மாம்பழம்"]),
    ("Sapota", "Fresh Fruits", "Pan-India", True, ["Chikoo", "சப்போட்டா"]),

    # ── Hostel & Canteen Bites (10) ──
    ("Bread Omelette", "Hostel & Canteen Bites", "Pan-India", False, ["Bread Omelet", "பிரெட் ஆம்லெட்"]),
    ("Plain Omelette", "Hostel & Canteen Bites", "Pan-India", False, ["Egg Omelette", "ஆம்லெட்"]),
    ("Boiled Egg", "Hostel & Canteen Bites", "Pan-India", False, ["Hard Boiled Egg", "அவித்த முட்டை"]),
    ("Egg Bhurji", "Hostel & Canteen Bites", "Pan-India", False, ["Scrambled Eggs", "Muttai Poriyal"]),
    ("Veg Sandwich", "Hostel & Canteen Bites", "Pan-India", True, ["Club Sandwich", "வெஜ் சாண்ட்விச்"]),
    ("Grilled Cheese Sandwich", "Hostel & Canteen Bites", "Pan-India", True, ["Cheese Sandwich"]),
    ("Instant Noodles", "Hostel & Canteen Bites", "Pan-India", True, ["Maggi", "Maggi Noodles", "மேகி"]),
    ("Egg Maggi", "Hostel & Canteen Bites", "Pan-India", False, ["Egg Noodles Maggi"]),
    ("Veg Fried Rice", "Hostel & Canteen Bites", "Pan-India", True, ["Chinese Fried Rice"]),
    ("French Fries", "Hostel & Canteen Bites", "Pan-India", True, ["Potato Fries", "விரல் உருளை"]),

    # ── Sweets & Traditional Desserts (8) ──
    ("Rava Kesari", "Sweets & Traditional Desserts", "South Indian", True, ["Kesari", "Sooji Halwa", "கேசரி"]),
    ("Semiya Payasam", "Sweets & Traditional Desserts", "South Indian", True, ["Vermicelli Kheer", "பாயாசம்"]),
    ("Sweet Pongal", "Sweets & Traditional Desserts", "South Indian", True, ["Sakkarai Pongal", "சர்க்கரை பொங்கல்"]),
    ("Gulab Jamun", "Sweets & Traditional Desserts", "Pan-India", True, ["குலாப் ஜாமுன்"]),
    ("Ladoo", "Sweets & Traditional Desserts", "Pan-India", True, ["Besan Ladoo", "Boondi Laddu", "லட்டு"]),
    ("Mysore Pak", "Sweets & Traditional Desserts", "South Indian", True, ["மைசூர் பாக்"]),
    ("Rasgulla", "Sweets & Traditional Desserts", "East Indian", True, ["ரஸகுல்லா"]),
    ("Halwa", "Sweets & Traditional Desserts", "Pan-India", True, ["Wheat Halwa", "அல்வா"]),
]


# Approximate nutrient group tags per food (up to 3 tags).
# Allowed values: protein, calcium, iron, fibre, vitamin_c
# Format: food_name -> (tags_csv_or_none, one_line_reason)
NUTRIENT_TAGS_INFO: Dict[str, Tuple[str | None, str]] = {
    # ── South Indian Breakfast (18) ──
    "Idli": (None, "Plain steamed refined rice-dominant staple"),
    "Dosa": (None, "Plain refined rice-lentil batter crepe"),
    "Masala Dosa": (None, "Refined dosa batter with spiced potato filling"),
    "Ghee Roast Dosa": (None, "Refined dosa batter roasted with ghee"),
    "Rava Dosa": (None, "Refined semolina and rice flour crepe"),
    "Onion Uttapam": (None, "Refined batter pancake with light onion topping"),
    "Ven Pongal": ("protein", "Rice cooked with moong dal (split yellow lentils)"),
    "Medu Vada": ("protein", "Urad dal (black gram) savoury fritter"),
    "Rava Upma": (None, "Refined semolina (sooji) breakfast dish"),
    "Semiya Upma": (None, "Refined vermicelli upma"),
    "Appam": (None, "Plain fermented rice batter hopper"),
    "Idiyappam": (None, "Plain steamed rice flour string hoppers"),
    "Puttu": (None, "Plain steamed rice flour with coconut"),
    "Poori Masala": (None, "Fried wheat poori with potato masala"),
    "Pesarattu": ("protein,iron,fibre", "Whole green gram (moong) dosa"),
    "Adai": ("protein,iron,fibre", "Mixed lentil (dal) savoury dosa"),
    "Ragi Dosa": ("calcium,iron,fibre", "Finger millet (ragi) flour dosa"),
    "Wheat Dosa": ("fibre", "Whole wheat flour dosa"),

    # ── Rice Varieties (16) ──
    "Steamed Rice": (None, "Plain white steamed rice"),
    "Curd Rice": ("protein,calcium", "Rice mixed with curd (yogurt)"),
    "Sambar Rice": ("protein,fibre", "Rice cooked with lentil and vegetable sambar"),
    "Rasam Rice": (None, "Plain rice with light spiced tamarind-tomato broth"),
    "Lemon Rice": (None, "Plain rice tempered with cooked lemon juice"),
    "Tamarind Rice": (None, "Plain rice with tamarind spice paste"),
    "Tomato Rice": (None, "Plain rice cooked with tomato masala"),
    "Coconut Rice": (None, "Plain rice tempered with grated coconut"),
    "Jeera Rice": (None, "Plain rice tempered with cumin seeds"),
    "Ghee Rice": (None, "Plain rice cooked with ghee"),
    "Vegetable Biryani": ("fibre", "Rice cooked with mixed vegetables"),
    "Vegetable Pulao": ("fibre", "Rice cooked with mixed vegetables"),
    "Khichdi": ("protein,fibre", "Moong dal and rice cooked together"),
    "Chicken Biryani": ("protein,iron", "Chicken meat cooked with rice"),
    "Egg Biryani": ("protein", "Egg cooked with spiced rice"),
    "Mutton Biryani": ("protein,iron", "Mutton meat cooked with rice"),

    # ── Breads & Tiffin (12) ──
    "Chapati": ("fibre", "Whole wheat flatbread"),
    "Phulka": ("fibre", "Whole wheat oil-free flatbread"),
    "Parotta": (None, "Refined maida layered flatbread"),
    "Kothu Parotta": ("protein", "Chopped parotta tossed with egg"),
    "Veg Kothu Parotta": (None, "Refined parotta tossed with light vegetables"),
    "Aloo Paratha": ("fibre", "Whole wheat flatbread stuffed with potato"),
    "Plain Paratha": ("fibre", "Whole wheat layered flatbread"),
    "Paneer Paratha": ("protein,calcium,fibre", "Whole wheat flatbread stuffed with paneer"),
    "Naan": (None, "Refined maida leavened flatbread"),
    "Bhatura": (None, "Deep-fried refined maida bread"),
    "Rumali Roti": (None, "Refined maida thin flatbread"),
    "Veechu Parotta": (None, "Refined maida flaky parotta"),

    # ── Dals, Sambar & Curries (18) ──
    "Sambar": ("protein,iron,fibre", "Toor dal and mixed vegetable lentil stew"),
    "Rasam": (None, "Light spiced tamarind-tomato broth"),
    "Dal Tadka": ("protein,iron,fibre", "Yellow lentil (toor dal) curry"),
    "Dal Makhani": ("protein,iron,fibre", "Whole black lentil (urad dal) curry"),
    "Chole Masala": ("protein,iron,fibre", "Chickpea (legume) curry"),
    "Rajma": ("protein,iron,fibre", "Kidney bean (legume) curry"),
    "Paneer Butter Masala": ("protein,calcium", "Paneer (cottage cheese) in tomato gravy"),
    "Palak Paneer": ("protein,calcium,iron", "Spinach leafy greens with paneer"),
    "Aloo Gobi": ("fibre", "Cauliflower and potato vegetable curry"),
    "Mor Kulambu": ("protein,calcium", "Buttermilk and curd-based curry"),
    "Vatha Kulambu": (None, "Tangy tamarind-based spiced curry"),
    "Kara Kulambu": (None, "Spicy tamarind-based curry"),
    "Aviyal": ("fibre", "Mixed vegetable and coconut stew"),
    "Vegetable Kootu": ("protein,fibre", "Vegetables cooked with dal (lentils)"),
    "Beans Poriyal": ("fibre", "Green beans vegetable stir-fry"),
    "Cabbage Poriyal": ("fibre", "Cabbage vegetable stir-fry"),
    "Potato Podimas": (None, "Spiced mashed potato side dish"),
    "Chicken Curry": ("protein,iron", "Chicken meat curry"),

    # ── Snacks & Street Food (16) ──
    "Chana Sundal": ("protein,iron,fibre", "Boiled chickpea (legume) snack"),
    "Masala Vada": ("protein,fibre", "Chana dal (split chickpea) lentil fritter"),
    "Onion Bajji": (None, "Deep-fried battered onion snack"),
    "Potato Bajji": (None, "Deep-fried battered potato snack"),
    "Banana Bajji": (None, "Deep-fried battered plantain snack"),
    "Mirchi Bajji": (None, "Deep-fried battered chilli snack"),
    "Bonda": (None, "Deep-fried potato-besan snack"),
    "Samosa": (None, "Deep-fried refined pastry with potato filling"),
    "Pani Puri": (None, "Fried crisp shells with spiced water"),
    "Bhel Puri": (None, "Puffed rice street snack"),
    "Murukku": (None, "Deep-fried rice flour spiral snack"),
    "Madras Mixture": (None, "Deep-fried savoury snack mix"),
    "Vegetable Cutlet": ("fibre", "Mixed vegetable patty"),
    "Veg Puff": (None, "Refined puff pastry snack"),
    "Egg Puff": ("protein", "Puff pastry with boiled egg filling"),
    "Papad": (None, "Thin crisp wafer served in small portions"),

    # ── Beverages (12) ──
    "Filter Coffee": (None, "Brewed coffee with modest milk content"),
    "Masala Tea": (None, "Brewed spiced tea with modest milk content"),
    "Ginger Tea": (None, "Brewed ginger tea with modest milk content"),
    "Black Tea": (None, "Plain brewed tea"),
    "Plain Milk": ("protein,calcium", "Whole/toned dairy milk"),
    "Buttermilk": ("calcium", "Diluted curd (yogurt) drink"),
    "Tender Coconut Water": (None, "Hydrating drink; not a primary source of the 5 groups"),
    "Badam Milk": ("protein,calcium", "Milk-based almond drink"),
    "Lemon Juice": ("vitamin_c", "Fresh citrus/lime juice"),
    "Sweet Lassi": ("protein,calcium", "Curd (yogurt)-based blended drink"),
    "Rose Milk": ("calcium", "Chilled dairy milk beverage"),
    "Fresh Sugarcane Juice": (None, "Mainly natural sugars"),

    # ── Fresh Fruits (10) ──
    "Banana": ("fibre", "Whole fresh fruit"),
    "Apple": ("fibre", "Whole fresh fruit"),
    "Papaya": ("fibre,vitamin_c", "Whole fresh fruit rich in vitamin C and fibre"),
    "Guava": ("fibre,vitamin_c", "Whole fresh fruit rich in vitamin C and fibre"),
    "Orange": ("fibre,vitamin_c", "Whole citrus fruit rich in vitamin C and fibre"),
    "Watermelon": ("fibre", "Whole fresh fruit"),
    "Pomegranate": ("fibre", "Whole fresh fruit arils"),
    "Grapes": ("fibre", "Whole fresh fruit"),
    "Mango": ("fibre,vitamin_c", "Whole fresh fruit rich in vitamin C and fibre"),
    "Sapota": ("fibre", "Whole fresh fruit"),

    # ── Hostel & Canteen Bites (10) ──
    "Bread Omelette": ("protein", "Egg omelette served with bread"),
    "Plain Omelette": ("protein", "Egg-based breakfast dish"),
    "Boiled Egg": ("protein", "Whole boiled egg"),
    "Egg Bhurji": ("protein", "Scrambled egg dish"),
    "Veg Sandwich": ("fibre", "Sandwich with fresh vegetable filling"),
    "Grilled Cheese Sandwich": ("calcium", "Cheese-based dairy sandwich"),
    "Instant Noodles": (None, "Refined wheat instant noodles"),
    "Egg Maggi": ("protein", "Instant noodles prepared with egg"),
    "Veg Fried Rice": ("fibre", "Rice stir-fried with mixed vegetables"),
    "French Fries": (None, "Deep-fried potato strips"),

    # ── Sweets & Traditional Desserts (8) ──
    "Rava Kesari": (None, "Refined semolina, ghee, and sugar sweet"),
    "Semiya Payasam": (None, "Sweet vermicelli dessert; conservative untagged"),
    "Sweet Pongal": (None, "Rice, jaggery, and ghee sweet"),
    "Gulab Jamun": (None, "Fried sweet in sugar syrup"),
    "Ladoo": (None, "Flour, ghee, and sugar sweet"),
    "Mysore Pak": (None, "Gram flour, ghee, and sugar sweet"),
    "Rasgulla": (None, "Milk-curd sweet in sugar syrup; conservative untagged"),
    "Halwa": (None, "Refined wheat, ghee, and sugar sweet"),
}


def seed_roles() -> None:
    """Ensure student and admin roles exist."""
    for role_name in ("student", "admin"):
        existing = Role.query.filter_by(name=role_name).first()
        if not existing:
            role = Role(name=role_name)
            db.session.add(role)
    db.session.commit()


def seed_catalogue() -> Tuple[int, int, int]:
    """Seed categories, foods, and aliases idempotently.
    
    Returns:
        (categories_added, foods_added, aliases_added)
    """
    seed_roles()

    # 1. Categories
    cats_added = 0
    cat_map: Dict[str, FoodCategory] = {}
    for name, desc, order in CATEGORIES_DATA:
        cat = FoodCategory.query.filter_by(name=name).first()
        if not cat:
            cat = FoodCategory(name=name, description=desc, sort_order=order)
            db.session.add(cat)
            cats_added += 1
        cat_map[name] = cat
    db.session.flush()

    # Refresh map with persisted IDs
    for name, _, _ in CATEGORIES_DATA:
        cat_map[name] = FoodCategory.query.filter_by(name=name).first()

    # 2. Foods and Aliases
    foods_added = 0
    aliases_added = 0

    for name, cat_name, region, is_veg, aliases in FOODS_DATA:
        name_norm = _norm(name)
        tags_value, _ = NUTRIENT_TAGS_INFO.get(name, (None, ""))
        food = FoodCatalogue.query.filter_by(name_normalized=name_norm).first()
        if not food:
            cat = cat_map.get(cat_name)
            food = FoodCatalogue(
                name=name,
                name_normalized=name_norm,
                category_id=cat.id if cat else None,
                region=region,
                is_vegetarian=is_veg,
                is_verified=True,
                status="active",
                nutrient_tags=tags_value,
            )
            db.session.add(food)
            db.session.flush()
            foods_added += 1
        elif food.nutrient_tags != tags_value:
            food.nutrient_tags = tags_value

        # Add aliases
        for alias in aliases:
            alias_norm = _norm(alias)
            existing_alias = FoodAlias.query.filter_by(alias_normalized=alias_norm).first()
            if not existing_alias:
                new_alias = FoodAlias(
                    food_id=food.id,
                    alias=alias,
                    alias_normalized=alias_norm,
                )
                db.session.add(new_alias)
                aliases_added += 1

    db.session.commit()
    return cats_added, foods_added, aliases_added


if __name__ == "__main__":
    from backend.app import create_app
    app = create_app()
    with app.app_context():
        c, f, a = seed_catalogue()
        print(f"[GutGuard Seeder] Completed. Added {c} categories, {f} foods, {a} aliases.")
        total_foods = FoodCatalogue.query.count()
        total_aliases = FoodAlias.query.count()
        print(f"[GutGuard Seeder] Total in catalogue: {total_foods} foods, {total_aliases} aliases.")

