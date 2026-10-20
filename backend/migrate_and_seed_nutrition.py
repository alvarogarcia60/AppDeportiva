import sqlite3
import uuid

def migrate_and_seed(db_path):
    print(f"=== Migrating and seeding {db_path} ===")
    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # 1. Migración de columnas
    food_cols = [c[1] for c in cur.execute("PRAGMA table_info(foods)").fetchall()]
    if "allergens" not in food_cols:
        cur.execute("ALTER TABLE foods ADD COLUMN allergens TEXT DEFAULT ''")
        print("Added allergens to foods")
    if "meal_type" not in food_cols:
        cur.execute("ALTER TABLE foods ADD COLUMN meal_type TEXT DEFAULT 'almuerzo,cena'")
        print("Added meal_type to foods")

    prof_cols = [c[1] for c in cur.execute("PRAGMA table_info(user_profiles)").fetchall()]
    if "allergens" not in prof_cols:
        cur.execute("ALTER TABLE user_profiles ADD COLUMN allergens TEXT DEFAULT ''")
        print("Added allergens to user_profiles")
    if "disliked_foods" not in prof_cols:
        cur.execute("ALTER TABLE user_profiles ADD COLUMN disliked_foods TEXT DEFAULT ''")
        print("Added disliked_foods to user_profiles")
    if "favorite_foods" not in prof_cols:
        cur.execute("ALTER TABLE user_profiles ADD COLUMN favorite_foods TEXT DEFAULT ''")
        print("Added favorite_foods to user_profiles")

    con.commit()

    # 2. Asegurar categorías estándar
    categories = {
        "Carbohidratos": "Principal fuente de energía",
        "Proteínas": "Construcción y reparación de tejidos",
        "Grasas": "Energía y funciones hormonales",
        "Verduras": "Micronutrientes, fibra y saciedad"
    }

    cat_map = {}
    for cat_name, cat_desc in categories.items():
        cur.execute("SELECT id FROM food_categories WHERE name = ?", (cat_name,))
        row = cur.fetchone()
        if not row:
            cid = str(uuid.uuid4())
            cur.execute("INSERT INTO food_categories (id, name, description) VALUES (?, ?, ?)", (cid, cat_name, cat_desc))
            cat_map[cat_name] = cid
        else:
            cat_map[cat_name] = row[0]

    # También mapear categorías existentes alternativas
    for alt, main in [("Fuentes de Carbohidratos", "Carbohidratos"), ("Proteína Magra", "Proteínas"), ("Grasas Saludables", "Grasas"), ("Frutas y Verduras", "Verduras")]:
        cur.execute("SELECT id FROM food_categories WHERE name = ?", (alt,))
        row = cur.fetchone()
        if row:
            cat_map[alt] = row[0]

    # 3. Lista completa de alimentos con alérgenos y momentos del día
    # Alérgenos soportados: gluten, lactosa, frutos_secos, huevo, pescado, marisco, soja
    # meal_type: desayuno, almuerzo, cena, desayuno,almuerzo,cena, snack
    foods_data = [
        # Carbohidratos
        {"name": "Avena", "category": "Carbohidratos", "cal": 389, "prot": 16.9, "carb": 66.3, "fat": 6.9, "allergens": "gluten", "meal_type": "desayuno"},
        {"name": "Arroz blanco", "category": "Carbohidratos", "cal": 130, "prot": 2.7, "carb": 28.0, "fat": 0.3, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Boniato", "category": "Carbohidratos", "cal": 86, "prot": 1.6, "carb": 20.1, "fat": 0.1, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Pasta", "category": "Carbohidratos", "cal": 131, "prot": 5.0, "carb": 25.0, "fat": 1.1, "allergens": "gluten", "meal_type": "almuerzo,cena"},
        {"name": "Patata", "category": "Carbohidratos", "cal": 77, "prot": 2.0, "carb": 17.5, "fat": 0.1, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Gnocchis", "category": "Carbohidratos", "cal": 160, "prot": 4.0, "carb": 33.0, "fat": 0.5, "allergens": "gluten", "meal_type": "almuerzo,cena"},
        {"name": "Pan integral", "category": "Carbohidratos", "cal": 247, "prot": 13.0, "carb": 41.0, "fat": 3.4, "allergens": "gluten", "meal_type": "desayuno,snack"},
        {"name": "Quinoa", "category": "Carbohidratos", "cal": 120, "prot": 4.4, "carb": 21.3, "fat": 1.9, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Cuscús", "category": "Carbohidratos", "cal": 112, "prot": 3.8, "carb": 23.0, "fat": 0.2, "allergens": "gluten", "meal_type": "almuerzo,cena"},
        {"name": "Lentejas", "category": "Carbohidratos", "cal": 116, "prot": 9.0, "carb": 20.0, "fat": 0.4, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Garbanzos", "category": "Carbohidratos", "cal": 164, "prot": 8.9, "carb": 27.4, "fat": 2.6, "allergens": "", "meal_type": "almuerzo,cena"},

        # Proteínas
        {"name": "Pollo", "category": "Proteínas", "cal": 165, "prot": 31.0, "carb": 0.0, "fat": 3.6, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Pavo", "category": "Proteínas", "cal": 104, "prot": 24.0, "carb": 0.0, "fat": 1.0, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Ternera magra", "category": "Proteínas", "cal": 250, "prot": 26.0, "carb": 0.0, "fat": 15.0, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Cerdo magro", "category": "Proteínas", "cal": 143, "prot": 26.0, "carb": 0.0, "fat": 3.5, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Merluza", "category": "Proteínas", "cal": 72, "prot": 16.0, "carb": 0.0, "fat": 0.8, "allergens": "pescado", "meal_type": "almuerzo,cena"},
        {"name": "Atún", "category": "Proteínas", "cal": 132, "prot": 28.0, "carb": 0.0, "fat": 1.0, "allergens": "pescado", "meal_type": "almuerzo,cena"},
        {"name": "Salmón", "category": "Proteínas", "cal": 208, "prot": 20.0, "carb": 0.0, "fat": 13.0, "allergens": "pescado", "meal_type": "almuerzo,cena"},
        {"name": "Huevos", "category": "Proteínas", "cal": 155, "prot": 13.0, "carb": 1.1, "fat": 11.0, "allergens": "huevo", "meal_type": "desayuno,almuerzo,cena"},
        {"name": "Claras de huevo", "category": "Proteínas", "cal": 52, "prot": 11.0, "carb": 0.7, "fat": 0.2, "allergens": "huevo", "meal_type": "desayuno"},
        {"name": "Queso cottage", "category": "Proteínas", "cal": 98, "prot": 11.0, "carb": 3.4, "fat": 4.3, "allergens": "lactosa", "meal_type": "desayuno,snack"},
        {"name": "Tofu", "category": "Proteínas", "cal": 144, "prot": 16.0, "carb": 2.8, "fat": 8.7, "allergens": "soja", "meal_type": "almuerzo,cena"},

        # Grasas
        {"name": "AOVE", "category": "Grasas", "cal": 884, "prot": 0.0, "carb": 0.0, "fat": 100.0, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Aguacate", "category": "Grasas", "cal": 160, "prot": 2.0, "carb": 8.5, "fat": 15.0, "allergens": "", "meal_type": "desayuno,almuerzo,cena"},
        {"name": "Nueces", "category": "Grasas", "cal": 654, "prot": 15.0, "carb": 14.0, "fat": 65.0, "allergens": "frutos_secos", "meal_type": "desayuno,snack"},
        {"name": "Almendras", "category": "Grasas", "cal": 579, "prot": 21.0, "carb": 22.0, "fat": 50.0, "allergens": "frutos_secos", "meal_type": "desayuno,snack"},
        {"name": "Cacahuetes", "category": "Grasas", "cal": 567, "prot": 26.0, "carb": 16.0, "fat": 49.0, "allergens": "frutos_secos", "meal_type": "snack"},
        {"name": "Mantequilla de cacahuete", "category": "Grasas", "cal": 588, "prot": 25.0, "carb": 20.0, "fat": 50.0, "allergens": "frutos_secos", "meal_type": "desayuno,snack"},

        # Verduras (Esenciales para una dieta equilibrada y saciante)
        {"name": "Brócoli", "category": "Verduras", "cal": 34, "prot": 2.8, "carb": 7.0, "fat": 0.4, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Espinacas", "category": "Verduras", "cal": 23, "prot": 2.9, "carb": 3.6, "fat": 0.4, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Judías verdes", "category": "Verduras", "cal": 31, "prot": 1.8, "carb": 7.0, "fat": 0.1, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Calabacín", "category": "Verduras", "cal": 17, "prot": 1.2, "carb": 3.1, "fat": 0.3, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Pimiento", "category": "Verduras", "cal": 26, "prot": 1.0, "carb": 6.0, "fat": 0.2, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Tomate", "category": "Verduras", "cal": 18, "prot": 0.9, "carb": 3.9, "fat": 0.2, "allergens": "", "meal_type": "desayuno,almuerzo,cena"},
        {"name": "Zanahoria", "category": "Verduras", "cal": 41, "prot": 0.9, "carb": 10.0, "fat": 0.2, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Champiñones", "category": "Verduras", "cal": 22, "prot": 3.1, "carb": 3.3, "fat": 0.3, "allergens": "", "meal_type": "desayuno,almuerzo,cena"},
        {"name": "Cebolla", "category": "Verduras", "cal": 40, "prot": 1.1, "carb": 9.3, "fat": 0.1, "allergens": "", "meal_type": "almuerzo,cena"},
        {"name": "Lechuga", "category": "Verduras", "cal": 15, "prot": 1.4, "carb": 2.9, "fat": 0.2, "allergens": "", "meal_type": "almuerzo,cena"}
    ]

    for item in foods_data:
        cat_id = cat_map.get(item["category"])
        cur.execute("SELECT id FROM foods WHERE name = ?", (item["name"],))
        existing = cur.fetchone()
        if existing:
            cur.execute("""
                UPDATE foods 
                SET category_id = COALESCE(?, category_id),
                    calories_per_100g = ?,
                    protein_per_100g = ?,
                    carbs_per_100g = ?,
                    fat_per_100g = ?,
                    allergens = ?,
                    meal_type = ?
                WHERE id = ?
            """, (cat_id, item["cal"], item["prot"], item["carb"], item["fat"], item["allergens"], item["meal_type"], existing[0]))
        else:
            fid = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO foods (id, category_id, name, calories_per_100g, protein_per_100g, carbs_per_100g, fat_per_100g, serving_unit, allergens, meal_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'g', ?, ?)
            """, (fid, cat_id, item["name"], item["cal"], item["prot"], item["carb"], item["fat"], item["allergens"], item["meal_type"]))

    con.commit()
    con.close()
    print("Done successfully.")

if __name__ == "__main__":
    for p in ["AppDeportiva/dist/fittrack.db", "AppDeportiva/backend/fittrack.db"]:
        try:
            migrate_and_seed(p)
        except Exception as e:
            print(f"Error on {p}: {e}")

