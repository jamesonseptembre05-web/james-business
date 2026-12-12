import os, sqlite3, secrets, csv, io, json, time, hmac, hashlib
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, request, redirect, url_for, session, flash, render_template_string, send_file, abort, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

APP_DIR=os.path.dirname(os.path.abspath(__file__))
DB=os.environ.get("DATABASE_PATH", os.path.join(APP_DIR,"james_business.db"))
UPLOAD=os.environ.get("UPLOAD_FOLDER",os.path.join(APP_DIR,"uploads"))
os.makedirs(UPLOAD,exist_ok=True)
app=Flask(__name__)
app.secret_key=os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Lax",SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE","false").lower()=="true",MAX_CONTENT_LENGTH=8*1024*1024)
ADMIN_USER=os.environ.get("ADMIN_USERNAME","admin")
ADMIN_PASS=os.environ.get("ADMIN_PASSWORD","CHANGE-THIS-PASSWORD")
LANGS={"fr":"Français","ht":"Kreyòl","en":"English","es":"Español"}
TEXT={
"fr":{"home":"Accueil","products":"Produits","cart":"Panier","orders":"Suivi commande","login":"Connexion","admin":"Administration","about":"À propos","contact":"Contact","search":"Rechercher","add":"Ajouter au panier","checkout":"Commander","total":"Total","language":"Langue","welcome":"La puissance au service de votre récolte"},
"ht":{"home":"Akèy","products":"Pwodwi","cart":"Panye","orders":"Swiv kòmann","login":"Konekte","admin":"Administrasyon","about":"Sou nou","contact":"Kontak","search":"Chèche","add":"Mete nan panye","checkout":" pase kòmann","total":"Total","language":"Lang","welcome":"Pouvwa pou sèvi rekòt ou"},
"en":{"home":"Home","products":"Products","cart":"Cart","orders":"Track order","login":"Login","admin":"Admin","about":"About","contact":"Contact","search":"Search","add":"Add to cart","checkout":"Checkout","total":"Total","language":"Language","welcome":"Power at the service of your harvest"},
"es":{"home":"Inicio","products":"Productos","cart":"Carrito","orders":"Rastrear pedido","login":"Entrar","admin":"Administración","about":"Nosotros","contact":"Contacto","search":"Buscar","add":"Añadir al carrito","checkout":"Pagar","total":"Total","language":"Idioma","welcome":"La potencia al servicio de su cosecha"}}
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 c=db()
 c.executescript("""
 CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT,category TEXT,description TEXT,price REAL,currency TEXT DEFAULT 'GDS',stock INTEGER DEFAULT 0,image TEXT,active INTEGER DEFAULT 1,specs TEXT DEFAULT '',warranty TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,phone TEXT,password TEXT,points INTEGER DEFAULT 0,created TEXT);
 CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,code TEXT UNIQUE,customer_id INTEGER,name TEXT,phone TEXT,address TEXT,items TEXT,total REAL,currency TEXT,payment TEXT,payment_ref TEXT,status TEXT,created TEXT);
 CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY,customer TEXT,product_id INTEGER,rating INTEGER,comment TEXT,approved INTEGER DEFAULT 0,created TEXT);
 CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,name TEXT,phone TEXT,message TEXT,created TEXT);
 CREATE TABLE IF NOT EXISTS coupons(code TEXT PRIMARY KEY,discount REAL,kind TEXT,expires TEXT,uses INTEGER DEFAULT 0,active INTEGER DEFAULT 1);
 CREATE TABLE IF NOT EXISTS appointments(id INTEGER PRIMARY KEY,name TEXT,phone TEXT,date TEXT,subject TEXT,status TEXT DEFAULT 'Nouveau');
 CREATE TABLE IF NOT EXISTS complaints(id INTEGER PRIMARY KEY,name TEXT,phone TEXT,order_code TEXT,message TEXT,status TEXT DEFAULT 'Nouveau',created TEXT);
 CREATE TABLE IF NOT EXISTS resellers(id INTEGER PRIMARY KEY,name TEXT,phone TEXT,city TEXT,details TEXT,status TEXT DEFAULT 'En attente');
 CREATE TABLE IF NOT EXISTS admins(id INTEGER PRIMARY KEY,username TEXT UNIQUE,password TEXT,role TEXT);
 CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
 CREATE TABLE IF NOT EXISTS wishlists(customer_id INTEGER,product_id INTEGER,UNIQUE(customer_id,product_id));
 """)
 n=c.execute("SELECT COUNT(*) n FROM products").fetchone()["n"]
 if not n:
  products=[
   ("Moulin Model 180 – 7.5 HP","Moulins","Moulin à moteur essence pour maïs et produits secs.",65000,"GDS",10,"","Moteur essence 7.5 HP; broyage produits secs","Garantie selon conditions"),
   ("Moulin Model 150","Moulins","Moulin pour transformation de produits secs. Prix sur demande.",0,"GDS",5,"","Model 150","À confirmer"),
   ("Pièces et accessoires","Accessoires","Pièces de rechange et accessoires pour moulins. Prix sur demande.",0,"GDS",20,"","Selon pièce","À confirmer"),
   ("Cravates – Set 7","Accessoires","Ensemble de 7 cravates.",600,"USD",10,"","Set de 7",""),
   ("Cravates – Set 6","Accessoires","Ensemble de 6 cravates.",500,"USD",10,"","Set de 6","")]
  c.executemany("INSERT INTO products(name,category,description,price,currency,stock,image,specs,warranty) VALUES(?,?,?,?,?,?,?,?,?)",products)
 c.commit(); c.close()
init()
def t(k): return TEXT.get(session.get("lang","fr"),TEXT["fr"]).get(k,k)
def csrf():
 if "csrf" not in session: session["csrf"]=secrets.token_hex(16)
 return session["csrf"]
def verify_csrf():
 if request.method=="POST" and not hmac.compare_digest(request.form.get("csrf",""),session.get("csrf","")): abort(400,"Formulaire expiré. Rechargez la page.")
@app.before_request
def protect(): verify_csrf()
@app.context_processor
def inject(): return {"t":t,"csrf":csrf,"lang":session.get("lang","fr"),"langs":LANGS,"cart_count":sum(session.get("cart",{}).values())}
def admin_required(f):
 @wraps(f)
 def w(*a,**kw):
  if not session.get("admin"): return redirect(url_for("login"))
  return f(*a,**kw)
 return w
def customer_required(f):
 @wraps(f)
 def w(*a,**kw):
  if not session.get("customer"): return redirect(url_for("customer_login"))
  return f(*a,**kw)
 return w
BASE=r"""
<!doctype html><html lang="{{lang}}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#09264b"><title>{{title or 'JAMES BUSINESS'}}</title><link rel="manifest" href="/static/manifest.json"><style>
:root{--navy:#09264b;--blue:#1264ad;--green:#159447;--bg:#f3f6fa;--card:#fff;--fg:#172437}body.dark{--bg:#101923;--card:#1c2936;--fg:#edf4fb}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px Arial,sans-serif}header{background:var(--navy);color:white;padding:14px 4%;display:flex;gap:15px;align-items:center;justify-content:space-between;flex-wrap:wrap}header a{color:white;text-decoration:none;margin:0 6px}.brand{font-weight:bold;font-size:20px}.wrap{max-width:1150px;margin:auto;padding:20px}.hero{background:linear-gradient(120deg,#09264b,#1264ad);color:white;padding:38px 24px;border-radius:16px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}.card{background:var(--card);padding:16px;border-radius:13px;box-shadow:0 2px 10px #0001}.card img{width:100%;height:170px;object-fit:cover;border-radius:9px}.btn,button{display:inline-block;border:0;background:var(--green);color:white;padding:11px 15px;border-radius:8px;text-decoration:none;cursor:pointer}.secondary{background:var(--blue)}input,textarea,select{width:100%;padding:11px;margin:6px 0 12px;border:1px solid #ccd4df;border-radius:7px;background:var(--card);color:var(--fg)}label{font-weight:bold}table{width:100%;border-collapse:collapse;background:var(--card)}td,th{padding:10px;border-bottom:1px solid #ddd;text-align:left}.muted{opacity:.7}.price{font-size:20px;font-weight:bold;color:var(--green)}footer{text-align:center;padding:30px}.navlinks{display:flex;align-items:center;flex-wrap:wrap}.flash{background:#fff2c6;padding:10px;border-radius:7px;margin:10px 0}.dots{font-size:24px}.float{position:fixed;right:16px;bottom:16px;background:#159447;color:white;padding:14px;border-radius:50px;text-decoration:none;z-index:5}
</style></head><body><header><a class="brand" href="/">JAMES BUSINESS</a><nav class="navlinks"><a href="/">{{t('home')}}</a><a href="/products">{{t('products')}}</a><a href="/cart">{{t('cart')}} ({{cart_count}})</a><a href="/track">{{t('orders')}}</a><a href="/about">{{t('about')}}</a><a href="/contact">{{t('contact')}}</a><a href="/customer/login">Compte</a><a href="/admin">⋮</a><form method="post" action="/language" style="margin:0"><input type="hidden" name="csrf" value="{{csrf()}}"><select name="lang" onchange="this.form.submit()" style="width:auto;margin:0">{% for k,v in langs.items() %}<option value="{{k}}" {% if lang==k %}selected{% endif %}>{{v}}</option>{% endfor %}</select></form><button onclick="document.body.classList.toggle('dark')">☾</button></nav></header><main class="wrap">{% for m in get_flashed_messages() %}<div class="flash">{{m}}</div>{% endfor %}{{body|safe}}</main><footer>JAMES BUSINESS · Delmas 33, près de l’Hôpital La Paix · Haiti<br>La puissance au service de votre récolte</footer><a class="float" href="https://wa.me/33699916" target="_blank">WhatsApp</a><script>if('serviceWorker'in navigator){navigator.serviceWorker.register('/static/sw.js').catch(()=>{});}</script></body></html>
"""
def page(body,title="JAMES BUSINESS"): return render_template_string(BASE,body=body,title=title)
def formtoken(): return '<input type="hidden" name="csrf" value="'+csrf()+'">'
@app.route("/language",methods=["POST"])
def language(): session["lang"]=request.form.get("lang","fr") if request.form.get("lang") in LANGS else "fr"; return redirect(request.referrer or "/")
@app.route("/")
def home():
 c=db(); ps=c.execute("SELECT * FROM products WHERE active=1 ORDER BY id DESC LIMIT 6").fetchall(); c.close()
 body=f"""<section class="hero"><h1>JAMES BUSINESS</h1><h2>{t('welcome')}</h2><p>Moulins, pièces, accessoires et solutions pour produits secs.</p><a class="btn" href="/products">Voir les produits</a></section><h2>Nos produits</h2><div class="grid">{''.join(product_card(p) for p in ps)}</div><div class="grid" style="margin-top:20px"><div class="card"><h3>Livraison</h3><p>Contactez-nous pour confirmer les frais et délais de livraison.</p></div><div class="card"><h3>Paiement</h3><p>NatCash : 33699916 · MonCash : 47827134<br>Titulaire : Septembre Jameson. Vérification manuelle.</p></div><div class="card"><h3>Assistance</h3><p>WhatsApp : 33699916</p><a href="/appointment" class="btn">Prendre rendez-vous</a></div></div>"""
 return page(body)
def product_card(p):
 price=(f"{p['price']:,.0f} {p['currency']}" if p["price"] else "Prix sur demande")
 img=f'<img src="/uploads/{p["image"]}" alt="Produit">' if p["image"] else '<div style="height:170px;background:#e5edf5;border-radius:9px;display:grid;place-items:center">JAMES BUSINESS</div>'
 return f'<div class="card">{img}<h3>{p["name"]}</h3><p>{p["description"]}</p><div class="price">{price}</div><a class="btn" href="/add/{p["id"]}">{t("add")}</a> <a class="btn secondary" href="/product/{p["id"]}">Détails</a></div>'
@app.route("/products")
def products():
 q=request.args.get("q",""); c=db(); ps=c.execute("SELECT * FROM products WHERE active=1 AND (name LIKE ? OR category LIKE ? OR description LIKE ?)",(f"%{q}%",)*3).fetchall(); c.close()
 return page(f'<h1>{t("products")}</h1><form><input name="q" placeholder="{t("search")}"><button>{t("search")}</button></form><div class="grid">{"".join(product_card(p) for p in ps)}</div>')
@app.route("/product/<int:pid>")
def product(pid):
 c=db(); p=c.execute("SELECT * FROM products WHERE id=? AND active=1",(pid,)).fetchone(); rs=c.execute("SELECT * FROM reviews WHERE product_id=? AND approved=1",(pid,)).fetchall(); c.close()
 if not p: abort(404)
 body=product_card(p)+f'<h3>Fiche technique</h3><p>{p["specs"]}</p><p>Garantie : {p["warranty"]}</p><h3>Avis clients</h3>'+''.join(f'<p>⭐ {r["rating"]}/5 — {r["comment"]}</p>' for r in rs)+f'<form method="post" action="/review/{pid}">{formtoken()}<input name="customer" placeholder="Votre nom" required><select name="rating"><option>5</option><option>4</option><option>3</option><option>2</option><option>1</option></select><textarea name="comment" placeholder="Votre avis"></textarea><button>Envoyer avis</button></form><a href="/compare/{pid}">Ajouter à comparaison</a>'
 return page(body)
@app.route("/add/<int:pid>")
def add(pid):
 c=db(); exists=c.execute("SELECT id FROM products WHERE id=? AND active=1",(pid,)).fetchone(); c.close()
 if not exists: abort(404)
 cart=session.get("cart",{}); cart[str(pid)]=cart.get(str(pid),0)+1; session["cart"]=cart; return redirect("/cart")
@app.route("/cart")
def cart():
 c=db(); ids=list(session.get("cart",{})); ps=c.execute("SELECT * FROM products WHERE id IN ("+",".join("?"*len(ids))+")",ids).fetchall() if ids else []; c.close()
 total=sum(p["price"]*session["cart"].get(str(p["id"]),0) for p in ps)
 rows=''.join(f'<p>{p["name"]} × {session["cart"].get(str(p["id"]),0)} — {p["price"]*session["cart"].get(str(p["id"]),0):,.0f} {p["currency"]}</p>' for p in ps)
 return page(f'<h1>{t("cart")}</h1>{rows}<h3>{t("total")}: {total:,.0f} GDS*</h3><p class="muted">*Les produits en devises différentes sont affichés séparément à confirmer.</p><a class="btn" href="/checkout">Commander</a> <a href="/products">Continuer</a>')
@app.route("/checkout",methods=["GET","POST"])
def checkout():
 if request.method=="POST":
  f=request.form; cart=session.get("cart",{}); c=db(); ids=list(cart); ps=c.execute("SELECT * FROM products WHERE id IN ("+",".join("?"*len(ids))+")",ids).fetchall() if ids else []
  if not ps: flash("Votre panier est vide."); return redirect("/products")
  total=sum(p["price"]*cart.get(str(p["id"]),0) for p in ps); currency=ps[0]["currency"] if len({p["currency"] for p in ps})==1 else "À confirmer"
  code="JB"+secrets.token_hex(4).upper(); items=json.dumps([{"id":p["id"],"name":p["name"],"qty":cart.get(str(p["id"]),0),"price":p["price"],"currency":p["currency"]} for p in ps])
  c.execute("INSERT INTO orders(code,customer_id,name,phone,address,items,total,currency,payment,payment_ref,status,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(code,session.get("customer"),f["name"],f["phone"],f["address"],items,total,currency,f["payment"],f.get("payment_ref",""),"En attente de vérification",datetime.now().isoformat()))
  c.commit(); c.close(); session["cart"]={}; return page(f'<h1>Commande enregistrée</h1><p>Code de suivi : <b>{code}</b></p><p>Conservez ce code. Le paiement est vérifié manuellement.</p><a href="/track">Suivre ma commande</a>')
 return page(f'<h1>Finaliser la commande</h1><form method="post">{formtoken()}<label>Nom</label><input name="name" required><label>Téléphone</label><input name="phone" required><label>Adresse de livraison</label><textarea name="address" required></textarea><label>Paiement</label><select name="payment"><option>NatCash</option><option>MonCash</option><option>Espèces à confirmer</option></select><label>Référence de paiement (facultatif)</label><input name="payment_ref"><p>NatCash 33699916 / MonCash 47827134 — Septembre Jameson</p><button>{t("checkout")}</button></form>')
@app.route("/track",methods=["GET","POST"])
def track():
 result=""
 if request.method=="POST":
  c=db(); o=c.execute("SELECT * FROM orders WHERE code=?",(request.form.get("code","").upper(),)).fetchone(); c.close()
  result=f'<div class="card">Commande {o["code"]} : <b>{o["status"]}</b><p>{o["created"]}</p></div>' if o else '<p>Code introuvable.</p>'
 return page(f'<h1>Suivi de commande</h1><form method="post">{formtoken()}<input name="code" placeholder="Code JB..." required><button>Rechercher</button></form>{result}')
@app.route("/review/<int:pid>",methods=["POST"])
def review(pid):
 c=db(); c.execute("INSERT INTO reviews(customer,product_id,rating,comment,created) VALUES(?,?,?,?,?)",(request.form["customer"],pid,int(request.form["rating"]),request.form["comment"],datetime.now().isoformat())); c.commit(); c.close(); flash("Avis envoyé pour validation."); return redirect(f"/product/{pid}")
@app.route("/about")
def about(): return page('<h1>À propos de JAMES BUSINESS</h1><p>JAMES BUSINESS propose des moulins, pièces et accessoires pour la transformation du maïs, café, cacao, épices, arachides, manioc et autres produits secs.</p><p>Adresse : Delmas 33, près de l’Hôpital La Paix, Haïti.</p>')
@app.route("/contact",methods=["GET","POST"])
def contact():
 if request.method=="POST":
  c=db(); c.execute("INSERT INTO messages(name,phone,message,created) VALUES(?,?,?,?)",(request.form["name"],request.form["phone"],request.form["message"],datetime.now().isoformat())); c.commit(); c.close(); flash("Message envoyé."); return redirect("/contact")
 return page(f'<h1>Contact</h1><p>WhatsApp : 33699916 · <a href="https://www.google.com/maps/search/?api=1&query=Delmas+33+Hopital+La+Paix+Haiti">Voir sur Google Maps</a></p><form method="post">{formtoken()}<input name="name" placeholder="Nom" required><input name="phone" placeholder="Téléphone" required><textarea name="message" placeholder="Message" required></textarea><button>Envoyer</button></form>')
@app.route("/appointment",methods=["GET","POST"])
def appointment():
 if request.method=="POST":
  c=db(); c.execute("INSERT INTO appointments(name,phone,date,subject) VALUES(?,?,?,?)",(request.form["name"],request.form["phone"],request.form["date"],request.form["subject"])); c.commit(); c.close(); flash("Demande de rendez-vous reçue."); return redirect("/")
 return page(f'<h1>Rendez-vous</h1><form method="post">{formtoken()}<input name="name" placeholder="Nom" required><input name="phone" placeholder="Téléphone" required><input type="datetime-local" name="date" required><textarea name="subject" placeholder="Motif"></textarea><button>Envoyer</button></form>')
@app.route("/complaint",methods=["GET","POST"])
def complaint():
 if request.method=="POST":
  c=db(); c.execute("INSERT INTO complaints(name,phone,order_code,message,created) VALUES(?,?,?,?,?)",(request.form["name"],request.form["phone"],request.form.get("order_code",""),request.form["message"],datetime.now().isoformat())); c.commit(); c.close(); flash("Réclamation envoyée."); return redirect("/")
 return page(f'<h1>Réclamation / SAV</h1><form method="post">{formtoken()}<input name="name" placeholder="Nom" required><input name="phone" placeholder="Téléphone" required><input name="order_code" placeholder="Code commande"><textarea name="message" required></textarea><button>Envoyer</button></form>')
@app.route("/reseller",methods=["GET","POST"])
def reseller():
 if request.method=="POST":
  c=db(); c.execute("INSERT INTO resellers(name,phone,city,details) VALUES(?,?,?,?)",(request.form["name"],request.form["phone"],request.form["city"],request.form["details"])); c.commit(); c.close(); flash("Candidature revendeur reçue."); return redirect("/")
 return page(f'<h1>Devenir revendeur</h1><form method="post">{formtoken()}<input name="name" placeholder="Nom" required><input name="phone" placeholder="Téléphone" required><input name="city" placeholder="Ville" required><textarea name="details" placeholder="Présentez votre activité"></textarea><button>Envoyer</button></form>')
@app.route("/customer/register",methods=["GET","POST"])
def customer_register():
 if request.method=="POST":
  try:
   c=db(); c.execute("INSERT INTO customers(name,email,phone,password,created) VALUES(?,?,?,?,?)",(request.form["name"],request.form["email"].lower(),request.form["phone"],generate_password_hash(request.form["password"]),datetime.now().isoformat())); c.commit(); session["customer"]=c.execute("SELECT id FROM customers WHERE email=?",(request.form["email"].lower(),)).fetchone()["id"]; c.close(); return redirect("/account")
  except sqlite3.IntegrityError: flash("Cet email est déjà utilisé.")
 return page(f'<h1>Créer un compte client</h1><form method="post">{formtoken()}<input name="name" placeholder="Nom" required><input name="email" type="email" placeholder="Email" required><input name="phone" placeholder="Téléphone" required><input name="password" type="password" minlength="8" placeholder="Mot de passe (8 caractères min.)" required><button>Créer</button></form>')
@app.route("/customer/login",methods=["GET","POST"])
def customer_login():
 if request.method=="POST":
  c=db(); u=c.execute("SELECT * FROM customers WHERE email=?",(request.form["email"].lower(),)).fetchone(); c.close()
  if u and check_password_hash(u["password"],request.form["password"]): session["customer"]=u["id"]; return redirect("/account")
  flash("Identifiants incorrects.")
 return page(f'<h1>Connexion client</h1><form method="post">{formtoken()}<input name="email" type="email" required><input name="password" type="password" required><button>Connexion</button></form><a href="/customer/register">Créer un compte</a>')
@app.route("/account")
@customer_required
def account():
 c=db(); u=c.execute("SELECT * FROM customers WHERE id=?",(session["customer"],)).fetchone(); orders=c.execute("SELECT * FROM orders WHERE customer_id=?",(u["id"],)).fetchall(); c.close()
 return page(f'<h1>Bonjour {u["name"]}</h1><p>Points fidélité : {u["points"]}</p><h2>Mes commandes</h2>'+''.join(f'<p>{o["code"]} — {o["status"]}</p>' for o in orders)+'<a href="/logout">Déconnexion</a>')
@app.route("/logout")
def logout(): session.clear(); return redirect("/")
@app.route("/wishlist/<int:pid>")
@customer_required
def wishlist(pid):
 c=db(); c.execute("INSERT OR IGNORE INTO wishlists(customer_id,product_id) VALUES(?,?)",(session["customer"],pid)); c.commit(); c.close(); return redirect("/account")
@app.route("/compare/<int:pid>")
def compare(pid):
 c=db(); ps=c.execute("SELECT * FROM products WHERE id IN (?,?)",(pid,2 if pid!=2 else 1)).fetchall(); c.close()
 return page('<h1>Comparaison produits</h1><table><tr><th>Produit</th><th>Prix</th><th>Stock</th><th>Fiche technique</th></tr>'+''.join(f'<tr><td>{p["name"]}</td><td>{p["price"] or "Sur demande"} {p["currency"]}</td><td>{p["stock"]}</td><td>{p["specs"]}</td></tr>' for p in ps)+'</table>')
@app.route("/admin")
@admin_required
def admin():
 c=db(); counts={x:c.execute(f"SELECT COUNT(*) n FROM {x}").fetchone()["n"] for x in ["products","orders","customers","messages","appointments","complaints","resellers"]}; c.close()
 return page('<h1>Tableau de bord administrateur</h1><div class="grid">'+''.join(f'<div class="card"><h3>{k}</h3><p class="price">{v}</p></div>' for k,v in counts.items())+'</div><p><a class="btn" href="/admin/products">Produits / stock</a> <a class="btn" href="/admin/orders">Commandes</a> <a class="btn" href="/admin/reviews">Avis</a> <a class="btn" href="/admin/coupons">Coupons</a> <a class="btn" href="/admin/requests">Demandes clients</a> <a class="btn" href="/admin/export">Exporter CSV</a> <a href="/logout">Déconnexion</a>')
@app.route("/admin/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  if request.form["username"]==ADMIN_USER and hmac.compare_digest(request.form["password"],ADMIN_PASS):
   session.clear(); session["admin"]=True; return redirect("/admin")
  flash("Connexion refusée.")
 return page(f'<h1>Connexion administrateur</h1><form method="post">{formtoken()}<input name="username" placeholder="Identifiant"><input type="password" name="password" placeholder="Mot de passe"><button>Connexion</button></form>')
@app.route("/admin/products",methods=["GET","POST"])
@admin_required
def admin_products():
 c=db()
 if request.method=="POST":
  f=request.form; filename=""
  file=request.files.get("image")
  if file and file.filename:
   filename=secure_filename(file.filename)
   if not filename.lower().endswith((".png",".jpg",".jpeg",".webp")): abort(400,"Image invalide")
   file.save(os.path.join(UPLOAD,filename))
  c.execute("INSERT INTO products(name,category,description,price,currency,stock,image,specs,warranty) VALUES(?,?,?,?,?,?,?,?,?)",(f["name"],f["category"],f["description"],float(f["price"] or 0),f["currency"],int(f["stock"] or 0),filename,f["specs"],f["warranty"])); c.commit()
 ps=c.execute("SELECT * FROM products ORDER BY id DESC").fetchall(); c.close()
 return page(f'<h1>Gérer produits et inventaire</h1><form method="post" enctype="multipart/form-data">{formtoken()}<input name="name" placeholder="Nom produit" required><input name="category" placeholder="Catégorie"><textarea name="description" placeholder="Description"></textarea><input name="price" type="number" step="0.01" placeholder="Prix"><select name="currency"><option>GDS</option><option>USD</option></select><input name="stock" type="number" placeholder="Stock"><input name="specs" placeholder="Fiche technique"><input name="warranty" placeholder="Garantie"><input name="image" type="file" accept="image/*"><button>Ajouter produit</button></form><h2>Catalogue</h2><table><tr><th>Produit</th><th>Prix</th><th>Stock</th><th>Action</th></tr>'+''.join(f'<tr><td>{p["name"]}</td><td>{p["price"]} {p["currency"]}</td><td>{p["stock"]}</td><td><a href="/admin/deactivate/{p["id"]}">Désactiver</a></td></tr>' for p in ps)+'</table>')
@app.route("/admin/deactivate/<int:pid>")
@admin_required
def deactivate(pid):
 c=db(); c.execute("UPDATE products SET active=0 WHERE id=?",(pid,)); c.commit(); c.close(); return redirect("/admin/products")
@app.route("/admin/orders")
@admin_required
def admin_orders():
 c=db(); os_=c.execute("SELECT * FROM orders ORDER BY id DESC").fetchall(); c.close()
 return page('<h1>Commandes</h1><table><tr><th>Code</th><th>Client</th><th>Total</th><th>Paiement</th><th>Statut</th><th>Modifier</th><th>Facture</th></tr>'+''.join(f'<tr><td>{o["code"]}</td><td>{o["name"]} / {o["phone"]}</td><td>{o["total"]} {o["currency"]}</td><td>{o["payment"]} {o["payment_ref"]}</td><td>{o["status"]}</td><td><a href="/admin/status/{o["id"]}/Confirmée">Confirmer</a> · <a href="/admin/status/{o["id"]}/Expédiée">Expédier</a> · <a href="/admin/status/{o["id"]}/Livrée">Livrer</a></td><td><a href="/invoice/{o["code"]}">PDF</a></td></tr>' for o in os_)+'</table>')
@app.route("/admin/status/<int:oid>/<status>")
@admin_required
def status(oid,status):
 if status not in ["Confirmée","Expédiée","Livrée","Annulée","En attente de vérification"]: abort(400)
 c=db(); c.execute("UPDATE orders SET status=? WHERE id=?",(status,oid)); c.commit(); c.close(); return redirect("/admin/orders")
@app.route("/invoice/<code>")
def invoice(code):
 c=db(); o=c.execute("SELECT * FROM orders WHERE code=?",(code,)).fetchone(); c.close()
 if not o: abort(404)
 # Printable invoice; browser print can save as PDF without external PDF dependency.
 return page(f'<div class="card"><h1>FACTURE — JAMES BUSINESS</h1><p>Code : {o["code"]} · Date : {o["created"]}</p><p>Client : {o["name"]} · {o["phone"]}</p><p>Adresse : {o["address"]}</p><pre>{o["items"]}</pre><h2>Total : {o["total"]} {o["currency"]}</h2><p>Paiement : {o["payment"]} — {o["status"]}</p><button onclick="window.print()">Imprimer / Enregistrer PDF</button></div>')
@app.route("/admin/reviews")
@admin_required
def reviews():
 c=db(); rs=c.execute("SELECT * FROM reviews ORDER BY id DESC").fetchall(); c.close()
 return page('<h1>Modération des avis</h1>'+''.join(f'<div class="card"><p>{r["customer"]} · {r["rating"]}/5 · {r["comment"]}</p><a href="/admin/review/{r["id"]}/1">Approuver</a> · <a href="/admin/review/{r["id"]}/0">Refuser</a></div>' for r in rs))
@app.route("/admin/review/<int:rid>/<int:ok>")
@admin_required
def review_mod(rid,ok):
 c=db(); c.execute("UPDATE reviews SET approved=? WHERE id=?",(ok,rid)); c.commit(); c.close(); return redirect("/admin/reviews")
@app.route("/admin/coupons",methods=["GET","POST"])
@admin_required
def coupons():
 c=db()
 if request.method=="POST": c.execute("INSERT OR REPLACE INTO coupons(code,discount,kind,expires) VALUES(?,?,?,?)",(request.form["code"].upper(),float(request.form["discount"]),request.form["kind"],request.form["expires"])); c.commit()
 cs=c.execute("SELECT * FROM coupons").fetchall(); c.close()
 return page(f'<h1>Coupons / promotions</h1><form method="post">{formtoken()}<input name="code" placeholder="CODE" required><input name="discount" type="number" step=".01" placeholder="Valeur"><select name="kind"><option>percent</option><option>fixed</option></select><input name="expires" type="date"><button>Créer coupon</button></form>'+''.join(f'<p>{x["code"]} — {x["discount"]} {x["kind"]} — {x["expires"]}</p>' for x in cs))
@app.route("/admin/requests")
@admin_required
def requests_admin():
 c=db(); tables=["messages","appointments","complaints","resellers"]; out=[]
 for tab in tables:
  rows=c.execute(f"SELECT * FROM {tab} ORDER BY id DESC LIMIT 100").fetchall(); out.append(f"<h2>{tab}</h2><pre>"+json.dumps([dict(r) for r in rows],ensure_ascii=False,indent=2)+"</pre>")
 c.close(); return page('<h1>Demandes clients</h1>'+''.join(out))
@app.route("/admin/export")
@admin_required
def export():
 c=db(); rows=c.execute("SELECT code,name,phone,address,total,currency,payment,payment_ref,status,created FROM orders").fetchall(); c.close()
 s=io.StringIO(); w=csv.writer(s); w.writerow(rows[0].keys() if rows else ["code","name","phone","address","total","currency","payment","payment_ref","status","created"]); w.writerows([tuple(r) for r in rows])
 return send_file(io.BytesIO(s.getvalue().encode("utf-8-sig")),mimetype="text/csv",as_attachment=True,download_name="james_business_commandes.csv")
@app.route("/robots.txt")
def robots(): return "User-agent: *\nAllow: /\n"
@app.route("/static/manifest.json")
def manifest(): return jsonify({"name":"JAMES BUSINESS","short_name":"JAMES","start_url":"/","display":"standalone","background_color":"#09264b","theme_color":"#09264b"})
@app.route("/static/sw.js")
def sw(): return "self.addEventListener('install',e=>self.skipWaiting()); self.addEventListener('fetch',e=>{});",200,{"Content-Type":"application/javascript"}
@app.errorhandler(400)
def bad(e): return page(f"<h1>Erreur</h1><p>{e}</p><a href='/'>Retour</a>"),400
@app.errorhandler(404)
def missing(e): return page("<h1>Page introuvable</h1><a href='/'>Retour à l’accueil</a>"),404
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
