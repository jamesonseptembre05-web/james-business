app
from flask import Flask, render_template_string

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>JAMES BUSINESS</title>
<style>
body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f2f5fa;
    color: #222;
}
header {
    background: #073b75;
    color: white;
    text-align: center;
    padding: 25px 10px;
}
header h1 { margin: 0; }
nav {
    background: #052b55;
    padding: 13px;
    text-align: center;
}
nav a {
    color: white;
    margin: 10px;
    text-decoration: none;
}
.banner {
    background: white;
    text-align: center;
    padding: 25px 10px;
}
h2 { color: #073b75; text-align: center; }
.products {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
    gap: 18px;
    padding: 15px;
}
.card {
    background: white;
    padding: 15px;
    border-radius: 12px;
    box-shadow: 0 2px 8px #ccc;
    text-align: center;
}
.card img {
    width: 100%;
    height: 190px;
    object-fit: cover;
    border-radius: 8px;
}
.price {
    color: #073b75;
    font-weight: bold;
    font-size: 20px;
}
.whatsapp {
    display: block;
    background: #25D366;
    color: white;
    padding: 12px;
    margin: 9px 0;
    border-radius: 7px;
    text-decoration: none;
    font-weight: bold;
}
section {
    background: white;
    margin: 15px;
    padding: 20px;
    border-radius: 10px;
}
footer {
    background: #073b75;
    color: white;
    text-align: center;
    padding: 20px;
}
</style>
</head>

<body>

<header>
<h1>JAMES BUSINESS</h1>
<p>La puissance au service de votre récolte</p>
</header>

<nav>
<a href="#accueil">Accueil</a>
<a href="#produits">Produits</a>
<a href="#paiement">Paiement</a>
<a href="#contact">Contact</a>
</nav>

<div class="banner" id="accueil">
<h2>Bienvenue chez JAMES BUSINESS</h2>
<p>Des équipements pour faciliter vos travaux de transformation.</p>
</div>

<h2 id="produits">Nos produits</h2>

<div class="products">

<div class="card">
<img src="https://images.unsplash.com/photo-1581092160562-40aa08e78837?w=700" alt="Équipement">
<h3>Moulin modèle 180</h3>
<p>Moteur à essence de 7.5 HP.</p>
<p>Pour maïs, café, cacao, arachides et épices.</p>
<p class="price">65 000 GDS</p>
<a class="whatsapp" href="https://wa.me/50933699916?text=Bonjour%2C%20je%20veux%20commander%20le%20moulin%20mod%C3%A8le%20180">
Commander sur WhatsApp 1
</a>
<a class="whatsapp" href="https://wa.me/50947827134?text=Bonjour%2C%20je%20veux%20commander%20le%20moulin%20mod%C3%A8le%20180">
Commander sur WhatsApp 2
</a>
</div>

<div class="card">
<img src="https://images.unsplash.com/photo-1581092334651-ddf26d9a09d0?w=700" alt="Machine">
<h3>Moulin modèle 150</h3>
<p>Pour la transformation de produits secs.</p>
<p class="price">Contactez-nous pour le prix</p>
<a class="whatsapp" href="https://wa.me/50933699916?text=Bonjour%2C%20je%20veux%20des%20informations%20sur%20le%20moulin%20150">
WhatsApp 1
</a>
<a class="whatsapp" href="https://wa.me/50947827134?text=Bonjour%2C%20je%20veux%20des%20informations%20sur%20le%20moulin%20150">
WhatsApp 2
</a>
</div>

<div class="card">
<img src="https://images.unsplash.com/photo-1581092580497-e0d23cbdf1dc?w=700" alt="Accessoires">
<h3>Pièces et accessoires</h3>
<p>Contactez-nous pour connaître les disponibilités.</p>
<a class="whatsapp" href="https://wa.me/50933699916?text=Bonjour%2C%20je%20cherche%20des%20pi%C3%A8ces%20et%20accessoires">
WhatsApp 1
</a>
<a class="whatsapp" href="https://wa.me/50947827134?text=Bonjour%2C%20je%20cherche%20des%20pi%C3%A8ces%20et%20accessoires">
WhatsApp 2
</a>
</div>

<div class="card">
<img src="https://images.unsplash.com/photo-1529139574466-a303027c1d8b?w=700" alt="Cravates">
<h3>Cravates</h3>
<p>Découvrez nos articles disponibles.</p>
<a class="whatsapp" href="https://wa.me/50933699916?text=Bonjour%2C%20je%20veux%20des%20informations%20sur%20les%20cravates">
WhatsApp 1
</a>
<a class="whatsapp" href="https://wa.me/50947827134?text=Bonjour%2C%20je%20veux%20des%20informations%20sur%20les%20cravates">
WhatsApp 2
</a>
</div>

</div>

<section id="paiement">
<h2>Modes de paiement</h2>
<p><b>NatCash :</b> 3369 9916</p>
<p><b>MonCash :</b> 4782 7134</p>
<p><b>Nom du titulaire :</b> Septembre Jameson</p>
</section>

<section id="contact">
<h2>Contactez-nous</h2>
<p><b>Adresse :</b> Delmas 33, près de l'Hôpital La Paix.</p>
<p>WhatsApp : 3369 9916 / 4782 7134</p>
</section>

<footer>
<p>JAMES BUSINESS © 2026</p>
<p>La puissance au service de votre récolte</p>
</footer>

</body>
</html>
"""

@app.route("/")
def accueil():
    return render_template_string(HTML)

if __name__ == "__main__":
    app.run(debug=True)
