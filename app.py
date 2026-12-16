import os
import sqlite3
from flask import Flask, request, redirect, url_for, session, flash, render_template_string

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-this-secret-key")

DB_NAME = os.environ.get("DATABASE_PATH", "james_business.db")
ADMIN_USER = os.environ.get("ADMIN_USERNAME", os.environ.get("ADMIN_USER", "admin"))
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

WHATSAPP = "50947827134"
MONCASH = "4782 71 34"
NATCASH = "3369 99 16"
ACCOUNT_NAME = "Septembre Jameson"
LOCATION = "Delmas 33, près de l'Hôpital La Paix"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer TEXT,
            phone TEXT,
            product TEXT,
            quantity INTEGER,
            address TEXT,
            payment TEXT,
            reference TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            phone TEXT,
            message TEXT
        )
    """)

    count = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    if count == 0:
        products = [
            ("Moulin Model 180 - 7.5 HP",
             "Moulin à maïs et produits secs.",
             "65 000 GDS"),
            ("Moulin Model 150",
             "Moulin pour différents produits secs.",
             "Sur demande"),
            ("Pièces et accessoires",
             "Accessoires et pièces pour moulins.",
             "Sur demande"),
            ("Ensemble cravate 7 pièces",
             "Avec nœud papillon, broche, mouchoir, boutons de manchette, pince et bague.",
             "3 000 GDS"),
            ("Ensemble cravate 6 pièces",
             "Sans nœud papillon. Avec accessoires.",
             "2 500 GDS")
        ]
        conn.executemany(
            "INSERT INTO products (name, description, price) VALUES (?, ?, ?)",
            products
        )

    conn.commit()
    conn.close()


init_db()
STYLE = """
<style>
*{box-sizing:border-box}
body{margin:0;font-family:Arial;background:#f2f5fa;color:#17243a}
header{background:#073b78;color:white;padding:22px;text-align:center}
header h1{margin:0;font-size:28px}
nav{background:#052c59;padding:13px;text-align:center}
nav a{color:white;margin:8px;text-decoration:none;font-weight:bold}
main{max-width:1000px;margin:25px auto;padding:15px}
.card{background:white;padding:20px;margin:15px 0;border-radius:12px;
box-shadow:0 2px 8px #0001}
button,.btn{background:#0755a5;color:white;padding:12px 18px;
border:0;border-radius:7px;text-decoration:none;cursor:pointer}
input,textarea,select{width:100%;padding:12px;margin:8px 0;
border:1px solid #bbb;border-radius:6px}
footer{background:#052c59;color:white;text-align:center;padding:25px}
h2{color:#073b78}
.price{font-weight:bold;color:#08733c}
</style>
"""

def page(title, content):
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="fr">
    <head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{{title}} - JAMES BUSINESS</title>
    """ + STYLE + """
    </head>
    <body>
    <header>
      <h1>JAMES BUSINESS</h1>
      <p>La puissance au service de votre récolte</p>
    </header>
    <nav>
      <a href="/">Accueil</a>
      <a href="/#produits">Produits</a>
      <a href="/commande">Commander</a>
      <a href="/contact">Contact</a>
    </nav>
    <main>{{content|safe}}</main>
    <footer>
      <p>JAMES BUSINESS - Delmas 33, près de l'Hôpital La Paix</p>
      <p>MonCash : {{moncash}} | NatCash : {{natcash}}</p>
      <p>Compte : {{account}}</p>
      <p>WhatsApp : {{phone}}</p>
    </footer>
    </body>
    </html>
    """, title=title, content=content, moncash=MONCASH,
       natcash=NATCASH, account=ACCOUNT_NAME, phone="4782 71 34")


@app.route("/")
def home():
    conn = get_db()
    products = conn.execute(
        "SELECT * FROM products ORDER BY id DESC"
    ).fetchall()
    conn.close()

    content = """
    <div class="card">
      <h2>Bienvenue chez JAMES BUSINESS</h2>
      <p>Votre partenaire pour les moulins, accessoires
      et articles de qualité.</p>
      <a class="btn" href="/commande">Passer une commande</a>
    </div>
    <h2 id="produits">Nos produits</h2>
    """

    for p in products:
        content += f"""
        <div class="card">
          <h3>{p['name']}</h3>
          <p>{p['description']}</p>
          <p class="price">Prix : {p['price']}</p>
          <a class="btn" href="/commande">Commander</a>
        </div>
        """

    return page("Accueil", content)


@app.route("/commande", methods=["GET", "POST"])
def commande():
    if request.method == "POST":
        data = (
            request.form.get("customer", ""),
            request.form.get("phone", ""),
            request.form.get("product", ""),
            request.form.get("quantity", "1"),
            request.form.get("address", ""),
            request.form.get("payment", ""),
            request.form.get("reference", "")
        )

        conn = get_db()
        conn.execute("""
            INSERT INTO orders
            (customer, phone, product, quantity, address, payment, reference)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, data)
        conn.commit()
        conn.close()

        message = (
            "Bonjour JAMES BUSINESS, je souhaite commander : "
            + data[2] + ". Quantité : " + data[3]
            + ". Nom : " + data[0]
            + ". Téléphone : " + data[1]
        )
        return redirect(
            "https://wa.me/" + WHATSAPP + "?text="
            + __import__("urllib.parse", fromlist=["quote"]).quote(message)
        )

    conn = get_db()
    products = conn.execute("SELECT name FROM products").fetchall()
    conn.close()

    options = "".join(
        f"<option>{p['name']}</option>" for p in products
    )

    content = f"""
    <div class="card">
      <h2>Formulaire de commande</h2>
      <form method="POST">
        <label>Nom complet</label>
        <input name="customer" required>
        <label>Téléphone</label>
        <input name="phone" required>
        <label>Produit</label>
        <select name="product">{options}</select>
        <label>Quantité</label>
        <input type="number" name="quantity" value="1" min="1" required>
        <label>Adresse de livraison</label>
        <input name="address" required>
        <label>Méthode de paiement</label>
        <select name="payment">
          <option>MonCash</option>
          <option>NatCash</option>
          <option>Autre</option>
        </select>
        <label>Référence de paiement (si disponible)</label>
        <input name="reference">
        <button type="submit">Envoyer la commande</button>
      </form>
    </div>
    """
    return page("Commander", content)


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        conn = get_db()
        conn.execute("""
            INSERT INTO messages (name, phone, message)
            VALUES (?, ?, ?)
        """, (
            request.form.get("name", ""),
            request.form.get("phone", ""),
            request.form.get("message", "")
        ))
        conn.commit()
        conn.close()
        return page("Message envoyé",
                    "<div class='card'><h2>Merci !</h2>"
                    "<p>Votre message a été enregistré.</p></div>")

    content = """
    <div class="card">
      <h2>Contactez-nous</h2>
      <form method="POST">
        <input name="name" placeholder="Votre nom" required>
        <input name="phone" placeholder="Votre téléphone" required>
        <textarea name="message" placeholder="Votre message"
        required></textarea>
        <button type="submit">Envoyer</button>
      </form>
      <p>WhatsApp : 4782 71 34</p>
    </div>
    """
    return page("Contact", content)
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        if (request.form.get("username") == ADMIN_USER
                and request.form.get("password") == ADMIN_PASSWORD):
            session["admin"] = True
            return redirect("/dashboard")

        return page("Connexion", """
        <div class="card"><h2>Identifiants incorrects</h2>
        <a href="/admin">Réessayer</a></div>
        """)

    return page("Administration", """
    <div class="card">
      <h2>Connexion administrateur</h2>
      <form method="POST">
        <input name="username" placeholder="Nom utilisateur" required>
        <input name="password" type="password"
        placeholder="Mot de passe" required>
        <button type="submit">Se connecter</button>
      </form>
    </div>
    """)


def admin_required():
    return session.get("admin") is True


@app.route("/dashboard")
def dashboard():
    if not admin_required():
        return redirect("/admin")

    conn = get_db()
    products = conn.execute("SELECT * FROM products").fetchall()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    messages = conn.execute("SELECT * FROM messages ORDER BY id DESC").fetchall()
    conn.close()

    content = """
    <div class="card">
      <h2>Tableau de bord administrateur</h2>
      <a class="btn" href="/ajouter-produit">Ajouter un produit</a>
      <a class="btn" href="/logout">Déconnexion</a>
    </div>
    <div class="card"><h2>Produits</h2>
    """

    for p in products:
        content += f"""
        <p>{p['name']} - {p['price']}
        <a href="/supprimer-produit/{p['id']}">Supprimer</a></p>
        """

    content += "</div><div class='card'><h2>Commandes</h2>"

    for o in orders:
        content += f"""
        <p><b>{o['customer']}</b> - {o['product']}
        - Quantité : {o['quantity']} - Téléphone : {o['phone']}
        - Paiement : {o['payment']}
        - Référence : {o['reference']}</p>
        """

    content += "</div><div class='card'><h2>Messages</h2>"

    for m in messages:
        content += f"""
        <p>{m['name']} - {m['phone']} : {m['message']}</p>
        """

    content += "</div>"
    return page("Administration", content)


@app.route("/ajouter-produit", methods=["GET", "POST"])
def ajouter_produit():
    if not admin_required():
        return redirect("/admin")

    if request.method == "POST":
        conn = get_db()
        conn.execute("""
            INSERT INTO products (name, description, price)
            VALUES (?, ?, ?)
        """, (
            request.form.get("name", ""),
            request.form.get("description", ""),
            request.form.get("price", "")
        ))
        conn.commit()
        conn.close()
        return redirect("/dashboard")

    return page("Ajouter un produit", """
    <div class="card">
      <h2>Ajouter un produit</h2>
      <form method="POST">
        <input name="name" placeholder="Nom du produit" required>
        <textarea name="description"
        placeholder="Description"></textarea>
        <input name="price" placeholder="Prix" required>
        <button type="submit">Enregistrer</button>
      </form>
    </div>
    """)


@app.route("/supprimer-produit/<int:product_id>")
def supprimer_produit(product_id):
    if not admin_required():
        return redirect("/admin")

    conn = get_db()
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    return redirect("/dashboard")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/sante")
def sante():
    return "JAMES BUSINESS fonctionne correctement !"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
    
