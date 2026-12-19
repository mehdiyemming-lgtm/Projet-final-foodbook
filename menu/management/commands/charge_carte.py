"""
Charge la carte du restaurant dans la base de données.

Emplacement : menu/management/commands/charge_carte.py
Lancement   : python manage.py charge_carte

Le script peut être relancé sans créer de doublons : un plat déjà présent
(même catégorie, même nom) est simplement mis à jour.
"""
from django.core.management.base import BaseCommand

from menu.models import Categorie, Plat

GRILLADE = " Servi avec houmous, ail et frites ou plantains (au choix)."
ACCOMP = "Accompagnement au choix : riz, frites, plantains ou légumes sautés."
SIZZLING = "Servi avec du guacamole, sauce tomate spéciale et crème sure."
POULET = "Poulet crispy ou grillé, accompagnement au choix : frites, plantains, riz ou légumes sautés."

# Chaque catégorie : (nom, [(plat, prix_fcfa, description), ...])
# L'ordre de cette liste est l'ordre de création des catégories.
CARTE = [
    ("Suggestion du chef", [
        ("Sélection de Rizo", 9000,
         "Délicieux riz jaune nappé d'une sauce onctueuse au fromage. Un classique gourmand, "
         "simple et irrésistible. Garni au choix : fajitas (poulet, viande ou crevettes) ou boneless au poulet."),
    ]),

    # Les plats présentés sur la page d'accueil (mêmes prix que sur l'accueil).
    ("Spécialités camerounaises", [
        ("Ndolé", 6500,
         "Feuilles de ndolé mijotées à la pâte d'arachide, servies aux crevettes et à la viande. "
         "Accompagnement au choix : plantains mûrs, miondo ou bâton de manioc."),
        ("Eru", 3500,
         "Feuilles d'eru et de waterleaf cuisinées à l'huile rouge avec viande, peau de bœuf et poisson fumé, "
         "servies avec du water fufu ou du garri."),
        ("Poulet DG", 4000,
         "Poulet sauté aux plantains mûrs frits, carottes, haricots verts et poivrons."),
        ("Taro sauce jaune", 4000,
         "Pilé de taro servi avec la sauce jaune traditionnelle à l'huile rouge, au poisson fumé et aux épices."),
        ("Poisson braisé", 7500,
         "Poisson frais mariné aux épices du pays et braisé au feu de bois, servi avec plantains, "
         "bâton de manioc ou frites. Prix selon la taille."),
        ("Fried Rice", 4000,
         "Riz sauté aux légumes, œuf et morceaux de poulet."),
    ]),

    ("Entrées", [
        ("Pain grillé au poulet, ail et fromage (6 pcs)", 6000,
         "Pain toasté, fromage fondu, ail, poulet grillé, guacamole, crème sure, sauce tomate."),
        ("Pain à l'ail (6 pcs)", 4000,
         "Pain à l'ail classique avec une généreuse couche de fromage fondu. "
         "Ajouter du chorizo pour une version piquante : +1 000 FCFA."),
        ("Panier de plantains frits", 4500, "Servi avec une sauce cocktail."),
        ("Panier de frites de pommes croustillantes", 4500, "Sauce au choix."),
        ("Crevettes panées", 5000, "Servies avec une sauce aigre douce."),
        ("Chicken tenders", 5000, "Bâtonnets de poulet panés servis avec une sauce moutarde au miel."),
        ("Mozzarella sticks", 5000,
         "Bâtonnets de mozzarella panés à la perfection, servis avec une sauce cocktail."),
        ("Nachos", 6000,
         "Chips mexicaines croustillantes recouvertes d'une fondue de cheddar et mozzarella, "
         "crème sure, guacamole, sauce mexicaine."),
        ("Ailes de poulet croustillantes", 6000, "Ailes de poulet panées, sauce Louisiana ou barbecue au choix."),
        ("Crevettes C4", 6000, "Succulentes crevettes servies avec notre sauce spéciale C4."),
        ("Supreme combo", 10000,
         "Délicieux mix de mozzarella sticks, pain à l'ail et au fromage, frites, tenders de poulet, "
         "ailes de poulet panées. Sauces : moutarde et miel, cocktail, barbecue."),
    ]),

    ("Salades", [
        ("Salade mexicaine", 6500,
         "Maïs, carottes râpées, laitue, poivron vert, haricots rouges, pamplemousse, avocat, "
         "mélange de fromages, filet de poulet grillé avec sauce mexicaine légèrement épicée."),
        ("Salade de crabe", 6500,
         "Bâtonnet de crabe, laitue, concombre, orange, fruits exotiques, avocat, câpres, "
         "servie avec une sauce cocktail à l'orange."),
        ("Salade de pâtes au thon", 6500,
         "Thon, fusilis aux 3 couleurs, carottes râpées, maïs doux, câpres, olives, oignon nouveau, "
         "sauce mayo citronnée."),
        ("Salade César au poulet", 6500,
         "Filet de poulet (grillé ou pané), laitue, fromage parmesan, croûtons croustillants, sauce César."),
        ("Steak salade", 6500,
         "Filet de bœuf mariné, salade mesclun, concombre, carottes râpées, fromage parmesan, "
         "graines de sésame, sauce balsamique."),
        ("Salade shawarma", 6500,
         "Shawarma de bœuf mariné, salade mesclun, oignons, radis, menthe fraîche, persil, "
         "tomates grillées, chou-fleur, noix, raisins, sauce balsamique au miel."),
        ("Salade crevettes", 7000,
         "Crevettes poêlées, carottes râpées, betteraves, avocat, maïs doux, câpres, nouilles sautées, "
         "chou rouge, sauce à l'orange et aux herbes."),
        ("Salade saumon et chèvre", 9000,
         "Saumon fumé, fromage de chèvre, feuilles de menthe, concombre, gingembre mariné, câpres, sauce ranch."),
    ]),

    ("Plats principaux et sizzling", [
        ("Soupe du jour", 4500, ""),
        ("Bœuf stroganoff à la sauce crémeuse aux champignons", 7000, ""),
        ("Blanc de poulet grillé", 7000, ACCOMP + " Sauce crémeuse spéciale."),
        ("Filet de bœuf grillé", 7000, "Cuisson au choix. " + ACCOMP + " Sauce crémeuse maison."),
        ("Sizzling poulet ou bœuf", 10000, SIZZLING),
        ("Sizzling crevettes", 11000, SIZZLING),
        ("Quesadillas aux crevettes", 7500, SIZZLING),
        ("Quesadillas au bœuf ou poulet", 7000, SIZZLING),
        ("Cordon bleu de poulet", 7500,
         "Escalope de poulet panée farcie au jambon et au fromage, accompagnée d'une salade et de frites."),
        ("Poulet entier pané ou grillé", 14500, POULET),
        ("Demi poulet pané ou grillé", 7500, POULET),
        ("Escalope de poulet", 7000, "Escalope de poulet panée servie avec une salade et des frites."),
        ("Crevettes exotiques au curry", 7000, "Servies avec du riz au safran."),
        ("Poulet exotique au curry", 7000, "Servi avec du riz au safran."),
        ("Gambas grillées", 13500, ACCOMP),
    ]),

    ("Grillades", [
        ("Plat brochette tawouk", 7000, "Brochettes de poulet mariné grillé." + GRILLADE),
        ("Côte de porc", 6500, GRILLADE.strip()),
        ("Saucisses de bœuf", 5500, GRILLADE.strip()),
        ("Plat brochette de bœuf", 7000, GRILLADE.strip()),
        ("Plat kebab", 7000, "Brochettes de viande hachée grillée." + GRILLADE),
        ("Poulet entier grillé", 14500, GRILLADE.strip()),
        ("Demi poulet grillé", 7500, GRILLADE.strip()),
        ("Mix grill", 8000,
         "Assortiment de brochette de bœuf, brochette de tawouk et deux brochettes de kebab, "
         "servi avec houmous, sauce ail et frites."),
    ]),

    ("Mezzés froids", [
        ("Fattouch", 5000, "Salade, feuilles de menthe, pain libanais crispy, sauce citronnée au sumac."),
        ("Taboulé", 5000, "Salade de persil avec tomates, oignons, sauce citronnée."),
        ("Labneh", 5000, "Fromage frais à base de yaourt, servi avec un filet d'huile d'olive."),
        ("Labneh spécial", 6000,
         "Fromage frais à base de yaourt, aux épices et herbes, servi avec un filet d'huile d'olive."),
        ("Baba ghannouj", 5000, "Caviar d'aubergine fumée mélangé à de la crème de sésame."),
        ("Houmous", 5000, "Purée de pois chiches, tahini et citron."),
        ("Houmous à l'avocat", 5500, "Purée de pois chiches, avocat, tahini et citron."),
        ("Houmous au pesto", 5500, "Purée de pois chiches, pesto, tahini et citron."),
    ]),

    ("Mezzés chauds", [
        ("Houmous aux crevettes", 6500, "Houmous garni de crevettes poêlées."),
        ("Houmous à la viande hachée", 6000, "Houmous garni de viande hachée."),
        ("Pommes de terre épicées", 4500, ""),
        ("Plat de shawarma de bœuf", 6500, ""),
        ("Plat de shawarma de poulet", 6500, ""),
        ("Plat de foie de poulet frit", 5500, ""),
        ("Makanek", 6500, "Petites saucisses libanaises légèrement épicées."),
        ("Soujouk", 6500, "Saucisses de bœuf épicées, sautées à l'ail."),
        ("Kebbé de viande", 5500, "Croquettes croustillantes à base de boulgour et de viande hachée."),
        ("Sambousik de viande", 4000, "Feuilletés frits farcis à la viande."),
        ("Sambousik de fromage", 5000, "Feuilletés frits farcis au fromage."),
    ]),

    ("Côté four", [
        ("Zaatar", 3000,
         "Pain plat traditionnel du Moyen-Orient garni de zaatar, sésame et huile d'olive."),
        ("Cheese manouche", 5000, "Pain plat libanais garni de fromage fondu."),
        ("Cheese et soujouk", 6000, "Galette au fromage et saucisse libanaise épicée."),
        ("Cheese et jambon / dinde", 6000, "Galette au fromage avec jambon ou dinde."),
        ("Lahme b ajin", 5000, "Pain plat libanais garni de viande hachée, oignons et épices."),
        ("Kafta et cheese wrap", 6000, "Wrap au kafta (viande hachée épicée) et fromage."),
        ("Chicken wrap", 6500, "Wrap au poulet grillé."),
    ]),

    ("Boissons chaudes", [
        ("Espresso", 1500, "Petit café corsé."),
        ("Dopio", 3000, "Double espresso."),
        ("Macchiato", 3000, "Espresso avec un peu de lait mousseux."),
        ("Bel rakwe libanais", 3000, "Café oriental aux épices."),
        ("Chocolat chaud au vin rouge", 5000, "Mélange original de chocolat chaud et vin rouge."),
        ("Chocolat chaud", 3000, "Classique et réconfortant."),
        ("Nescafé", 3000, "Café instantané."),
        ("Latte", 3000, "Café espresso allongé de lait chaud et d'une fine mousse onctueuse."),
        ("Cappuccino", 3500, "Café mousseux au lait, saupoudré de cacao."),
        ("Mochaccino", 3500, "Cappuccino au chocolat."),
        ("Sélection de thés", 2500, "Thés noirs, verts ou infusions."),
    ]),

    ("Boissons froides", [
        ("Sodas", 1000, "Coca, Sprite, Fanta, Top, Tonic..."),
        ("Eau gazeuse importée", 2500, ""),
        ("Boissons énergétiques locales", 1500, ""),
        ("Boissons énergétiques importées", 2500, ""),
        ("Eau minérale petite", 500, ""),
        ("Eau minérale grande", 1000, ""),
        ("Thé glacé", 3000, ""),
        ("3iran", 3000, "Yaourt frappé glacé citronné, populaire du Moyen-Orient."),
        ("Smirnoff Ice (black ou ananas)", 1500, ""),
    ]),

    ("Bières", [
        ("Brasseries et Guinness", 2000, "Petit modèle 2 000 FCFA, grand modèle 3 000 FCFA."),
        ("Heineken", 2500, ""),
        ("Corona", 2500, ""),
        ("Bavaria sans alcool", 2000, ""),
    ]),

    ("Milkshakes et smoothies", [
        ("Milkshake Oréo", 6000, ""),
        ("Milkshake Snickers", 6000, ""),
        ("Milkshake chocolat ou vanille", 6000, ""),
        ("Frappuccino, café frappé glacé", 6000, ""),
        ("Frozen mochaccino", 6000, ""),
    ]),

    ("Jus frais et glacés", [
        ("Jus d'orange frais", 4000, ""),
        ("Limonade fraîche ou mentholée", 4000, ""),
        ("Smoothies", 4000, ""),
        ("Jus naturel spécial", 4000, ""),
        ("Jus naturel classique", 3000, ""),
    ]),

    ("Vins", [
        ("Verre de vin (rouge, blanc ou rosé)", 4000, ""),
        ("Vin blanc sec ou moelleux", 25000, "Bouteille : 25 000 ou 40 000 FCFA selon le choix."),
        ("Vin rouge", 25000, "Bouteille : 25 000 / 30 000 / 90 000 FCFA selon le choix."),
        ("Vin château", 40000, "Bouteille : 40 000 / 60 000 / 70 000 / 90 000 FCFA selon le choix."),
        ("Vin supérieur", 120000,
         "Bouteille : 120 000 / 150 000 / 200 000 / 220 000 FCFA selon le choix."),
        ("Droit de bouchon", 5000, "5 000 ou 10 000 FCFA selon la bouteille."),
    ]),

    ("Vins mousseux", [
        ("Verre de vin mousseux", 6000, ""),
        ("Bouteille de vin mousseux", 30000, "30 000 ou 50 000 FCFA selon le choix."),
        ("Moscato, rosé et moelleux", 25000, ""),
        ("Droit de bouchon", 5000, ""),
    ]),

    ("Champagne", [
        ("Moët et Chandon brut", 80000, ""),
        ("Moët et Chandon nectar", 100000, ""),
        ("Moët et Chandon rosé", 110000, ""),
        ("Droit de bouchon", 10000, ""),
    ]),

    ("Liqueurs, digestifs et apéritifs", [
        ("Conso régulière", 4000, "Vodka, gin, rhum."),
        ("Bouteille supérieure", 60000, "Vodka, gin, rhum. 60 000 ou 80 000 FCFA selon le choix."),
        ("Conso cognac", 5000, ""),
        ("Bouteille de cognac", 50000, ""),
        ("VSOP conso", 7500, ""),
        ("VSOP bouteille", 75000, ""),
        ("Liqueur digestif conso", 5000, ""),
        ("Liqueur digestif bouteille", 50000, ""),
        ("XO conso", 9000, ""),
        ("XO bouteille", 90000, ""),
    ]),

    ("Whisky", [
        ("Conso 6 ans", 3000, ""),
        ("Conso 10 / 12 ans", 6000, ""),
        ("Conso 15 ans", 10000, ""),
        ("Bouteille régulière", 25000, "25 000 ou 30 000 FCFA selon le choix."),
        ("Bouteille 12 ans et équivalent", 35000, "35 000 ou 45 000 FCFA selon le choix."),
        ("Bouteille 15 ans et équivalent", 80000, ""),
        ("Bouteille 18 ans et équivalent", 90000, ""),
        ("Bouteille 21 ans et équivalent", 250000, ""),
        ("Bouteille royale", 300000, ""),
        ("Dewars", 80000, ""),
        ("Chivas 18 ans", 90000, ""),
        ("Glenfiddich 18 ans", 100000, ""),
        ("Macallan 18 ans", 280000, ""),
    ]),
]

# Plats retirés de la carte : ils sont masqués (pas supprimés) s'ils sont déjà en base.
# Le poisson braisé est désormais dans « Spécialités camerounaises ».
PLATS_RETIRES = [
    ("Plats principaux et sizzling", "Poisson braisé"),
]


class Command(BaseCommand):
    help = "Charge la carte du restaurant (catégories, plats et prix) dans la base de données."

    def handle(self, *args, **options):
        nb_categories = 0
        nb_plats = 0

        for nom_categorie, plats in CARTE:
            categorie, cree = Categorie.objects.get_or_create(nom=nom_categorie)
            nb_categories += int(cree)

            for nom, prix, description in plats:
                _, cree = Plat.objects.update_or_create(
                    categorie=categorie,
                    nom=nom,
                    defaults={
                        "prix_fcfa": prix,
                        "description": description,
                        "visible": True,
                    },
                )
                nb_plats += int(cree)

        for nom_categorie, nom in PLATS_RETIRES:
            Plat.objects.filter(categorie__nom=nom_categorie, nom=nom).update(visible=False)

        total = sum(len(plats) for _, plats in CARTE)
        self.stdout.write(self.style.SUCCESS(
            f"Carte chargée : {nb_categories} catégorie(s) et {nb_plats} plat(s) créés "
            f"({total} plats au total dans la carte)."
        ))
