from datetime import datetime, timedelta
import json
from pathlib import Path
import os, shutil, uuid
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from sqlalchemy import create_engine, String, Integer, Float, Boolean, ForeignKey, DateTime, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker, Session
from passlib.context import CryptContext

ROOT=Path(__file__).resolve().parent.parent
UPLOAD=ROOT/'uploads'; UPLOAD.mkdir(exist_ok=True)
DB=ROOT/'database'/'marketplace.db'; DB.parent.mkdir(exist_ok=True)
engine=create_engine(f'sqlite:///{DB.as_posix()}', connect_args={'check_same_thread':False})
SessionLocal=sessionmaker(bind=engine, expire_on_commit=False)
pwd=CryptContext(schemes=['pbkdf2_sha256'],deprecated='auto')
class Base(DeclarativeBase): pass
class User(Base):
 __tablename__='users'; id:Mapped[int]=mapped_column(primary_key=True); name:Mapped[str]=mapped_column(String(100)); email:Mapped[str]=mapped_column(String(180),unique=True,index=True); phone:Mapped[str]=mapped_column(String(30),default=''); password:Mapped[str]=mapped_column(String(255)); role:Mapped[str]=mapped_column(String(20),default='buyer'); approved:Mapped[bool]=mapped_column(Boolean,default=True); status:Mapped[str]=mapped_column(String(20),default="active"); location:Mapped[str]=mapped_column(String(120),default=''); language:Mapped[str]=mapped_column(String(10),default='en'); business:Mapped[str]=mapped_column(String(120),default=''); category:Mapped[str]=mapped_column(String(80),default=''); story:Mapped[str]=mapped_column(Text,default=''); created:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Product(Base):
 __tablename__='products'; id:Mapped[int]=mapped_column(primary_key=True); seller_id:Mapped[int]=mapped_column(ForeignKey('users.id')); name:Mapped[str]=mapped_column(String(160)); category:Mapped[str]=mapped_column(String(80)); description:Mapped[str]=mapped_column(Text); price:Mapped[float]=mapped_column(Float); cost:Mapped[float]=mapped_column(Float,default=0); stock:Mapped[int]=mapped_column(Integer,default=0); image:Mapped[str]=mapped_column(String(250),default=''); made_to_order:Mapped[bool]=mapped_column(Boolean,default=False); prep_days:Mapped[int]=mapped_column(Integer,default=2); popularity:Mapped[int]=mapped_column(Integer,default=0); seller=relationship('User')
class Order(Base):
 __tablename__='orders'; id:Mapped[int]=mapped_column(primary_key=True); buyer_id:Mapped[int]=mapped_column(ForeignKey('users.id')); seller_id:Mapped[int]=mapped_column(ForeignKey('users.id')); status:Mapped[str]=mapped_column(String(30),default='Placed'); total:Mapped[float]=mapped_column(Float); customer:Mapped[str]=mapped_column(String(120)); phone:Mapped[str]=mapped_column(String(30)); address:Mapped[str]=mapped_column(Text); created:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow); items=relationship('OrderItem',cascade='all,delete-orphan')
class OrderItem(Base):
 __tablename__='order_items'; id:Mapped[int]=mapped_column(primary_key=True); order_id:Mapped[int]=mapped_column(ForeignKey('orders.id')); product_id:Mapped[int]=mapped_column(ForeignKey('products.id')); name:Mapped[str]=mapped_column(String(160)); price:Mapped[float]=mapped_column(Float); quantity:Mapped[int]=mapped_column(Integer)
class Review(Base):
 __tablename__='reviews'; id:Mapped[int]=mapped_column(primary_key=True); buyer_id:Mapped[int]=mapped_column(ForeignKey('users.id')); product_id:Mapped[int]=mapped_column(ForeignKey('products.id')); rating:Mapped[int]=mapped_column(Integer); comment:Mapped[str]=mapped_column(Text)
class Progress(Base):
 __tablename__='progress'; id:Mapped[int]=mapped_column(primary_key=True); user_id:Mapped[int]=mapped_column(ForeignKey('users.id')); module_id:Mapped[int]=mapped_column(Integer); score:Mapped[int]=mapped_column(Integer); complete:Mapped[bool]=mapped_column(Boolean,default=False)
class Assessment(Base):
 __tablename__='assessments'; id:Mapped[int]=mapped_column(primary_key=True); user_id:Mapped[int]=mapped_column(ForeignKey('users.id')); score:Mapped[int]=mapped_column(Integer); skills:Mapped[str]=mapped_column(Text); created:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Support(Base):
 __tablename__='support'; id:Mapped[int]=mapped_column(primary_key=True); name:Mapped[str]=mapped_column(String(120)); email:Mapped[str]=mapped_column(String(180)); message:Mapped[str]=mapped_column(Text); created:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Body(BaseModel):
 model_config=ConfigDict(extra='allow')
 def get(self,key,default=None): return (self.model_extra or {}).get(key,default)
app=FastAPI(title='Sahaja Marketplace',version='1.0')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
app.mount('/uploads',StaticFiles(directory=UPLOAD),name='uploads')
def db():
 s=SessionLocal()
 try: yield s
 finally: s.close()
def user_required(uid:int, s:Session):
 u=s.get(User,uid)
 if not u: raise HTTPException(401,'Please sign in again.')
 return u
def admin(u):
 if u.role!='admin': raise HTTPException(403,'Administrator access required.')
def safe_user(u): return {'id':u.id,'name':u.name,'email':u.email,'phone':u.phone,'role':u.role,'approved':u.approved,'status':u.status,'location':u.location,'language':u.language,'business':u.business,'category':u.category,'story':u.story}
def require_active_seller(u):
 if u.role!='seller': raise HTTPException(403,'Seller access is required.')
 if not u.approved or u.status!='active': raise HTTPException(403,'Your registration request is pending admin approval.')
def product_json(p): return {'id':p.id,'seller_id':p.seller_id,'name':p.name,'category':p.category,'description':p.description,'price':p.price,'cost':p.cost,'stock':p.stock,'image':p.image,'made_to_order':p.made_to_order,'prep_days':p.prep_days,'popularity':p.popularity,'seller':p.seller.business or p.seller.name,'seller_name':p.seller.name,'location':p.seller.location}
def order_json(o): return {'id':o.id,'buyer_id':o.buyer_id,'seller_id':o.seller_id,'status':o.status,'total':o.total,'customer':o.customer,'phone':o.phone,'address':o.address,'created':o.created.isoformat(),'items':[{'product_id':i.product_id,'name':i.name,'price':i.price,'quantity':i.quantity} for i in o.items]}
@app.on_event('startup')
def startup():
 Base.metadata.create_all(engine)
 with engine.begin() as conn:
  columns={row[1] for row in conn.exec_driver_sql('PRAGMA table_info(users)').fetchall()}
  if 'status' not in columns: conn.exec_driver_sql("ALTER TABLE users ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active'")
  conn.exec_driver_sql("UPDATE users SET status=CASE WHEN role='seller' AND approved=0 THEN 'pending' ELSE 'active' END")
 with SessionLocal() as s:
  if s.query(User).count(): return
  adminu=User(name='Platform Admin',email='admin@sahaja.local',phone='9000000000',password=pwd.hash('Admin123!'),role='admin',approved=True)
  sellers=[]
  for i,(name,biz,loc,cat) in enumerate([('Lakshmi Rao','Lakshmi’s Kitchen','Mysuru','Homemade Foods'),('Asha N.','Asha Handloom','Dharwad','Clothing & Textiles'),('Meena Patil','Meena Makes','Belagavi','Handicrafts'),('Shobha K.','Shobha Home','Udupi','Home Decor'),('Rukmini H.','Rukmini Naturals','Hassan','Candles & Soaps'),('Farida B.','Farida Gifts','Bengaluru','Handmade Gifts')]):
   sellers.append(User(name=name,email=f'seller{i+1}@sahaja.local',phone=f'984500000{i}',password=pwd.hash('Seller123!'),role='seller',approved=True,location=loc,business=biz,category=cat,story=f'{biz} is an illustrative demo business sharing carefully made local products from {loc}.' ))
  buyer=User(name='Demo Buyer',email='buyer@sahaja.local',phone='9845000010',password=pwd.hash('Buyer123!'),role='buyer',approved=True,location='Mysuru')
  s.add_all([adminu,buyer,*sellers]); s.flush()
  entries=[('Ragi Ladoo Gift Box','Homemade Foods','Wholesome finger millet ladoos made in small batches.',320),('Mango Pickle, 500g','Homemade Foods','Traditional spiced mango pickle. No artificial colour.',240),('Coconut Burfi, 12 pcs','Homemade Foods','Fresh coconut sweet, packed for gifting.',280),('Handwoven Cotton Stole','Clothing & Textiles','Soft breathable cotton woven by hand.',780),('Ilkal Inspired Table Runner','Clothing & Textiles','A bright handwoven accent for your dining table.',650),('Block Print Cushion Cover','Clothing & Textiles','Natural cotton cover with artisan block print.',420),('Palm Leaf Basket','Handicrafts','Lightweight woven storage basket from local palms.',360),('Terracotta Tea Light Set','Home Decor','Set of four earthy, hand-finished tea light holders.',300),('Bamboo Wall Hanging','Home Decor','Naturally textured wall decor made by hand.',540),('Soy Wax Lavender Candle','Candles & Soaps','Gentle lavender candle in a reusable glass jar.',390),('Neem and Tulsi Soap Set','Candles & Soaps','Three mild, small-batch botanical soaps.',270),('Personalised Name Tag','Customized Products','Hand-painted wooden name tag made to order.',250),('Miniature Mysuru Palace Art','Handmade Gifts','A small original folk-art keepsake.',480),('Reusable Produce Bags, 3','Handmade Gifts','Washable cotton bags for everyday shopping.',220),('Crochet Flower Bouquet','Handicrafts','A cheerful handmade bouquet that lasts.',690),('Spice Blend Trio','Homemade Foods','Three home-ground spice blends, 100g each.',350),('Handmade Journal','Handmade Gifts','Recycled-paper journal with stitched cover.',320),('Macrame Plant Hanger','Home Decor','Cotton cord hanger for a favourite indoor plant.',460)]
  for i,(n,c,d,price) in enumerate(entries):
   owner=sellers[i%len(sellers)]; s.add(Product(seller_id=owner.id,name=n,category=c,description=d,price=price,cost=price*.52,stock=8+i%11,popularity=20-i,image=''))
  s.flush(); sample=s.query(Product).first()
  order=Order(buyer_id=buyer.id,seller_id=sample.seller_id,status='Delivered',total=sample.price,customer=buyer.name,phone=buyer.phone,address='Demo delivery · Mysuru')
  order.items.append(OrderItem(product_id=sample.id,name=sample.name,price=sample.price,quantity=1))
  s.add(order); s.add(Review(buyer_id=buyer.id,product_id=sample.id,rating=5,comment='Wonderful quality. Illustrative demo review.')); s.commit()
@app.get('/api/health')
def health(): return {'ok':True}
@app.post('/api/auth/register')
def register(b:Body,s:Session=Depends(db)):
 email=str(b.get('email','')).lower().strip(); name=str(b.get('name','')).strip(); password=str(b.get('password',''))
 if not name or '@' not in email or len(password)<8: raise HTTPException(400,'Enter your name, a valid email, and a password of at least 8 characters.')
 role=str(b.get('role','buyer')).lower().strip()
 if role not in ('buyer','seller'): raise HTTPException(400,'Choose either buyer or seller registration.')
 if s.query(User).filter_by(email=email).first(): raise HTTPException(400,'This email is already registered.')
 approved=role=='buyer'
 if role=='seller' and (not str(b.get('business','')).strip() or not str(b.get('category','')).strip()): raise HTTPException(400,'Seller registration needs a business name and category.')
 u=User(name=name,email=email,phone=str(b.get('phone','')),password=pwd.hash(password),role=role,approved=approved,status='active' if approved else 'pending',location=str(b.get('location','')),language=str(b.get('language','en')),business=str(b.get('business','')),category=str(b.get('category',''))); s.add(u); s.commit(); return {'user':safe_user(u),'message':'Your registration request has been sent to the admin for approval.' if role=='seller' else 'Buyer account created and active.'}
@app.post('/api/auth/login')
def login(b:Body,s:Session=Depends(db)):
 u=s.query(User).filter_by(email=str(b.get('email','')).lower().strip()).first()
 if not u or not pwd.verify(str(b.get('password','')),u.password): raise HTTPException(401,'Email or password is incorrect.')
 return {'user':safe_user(u)}
@app.get('/api/products')
def products(q:str='',category:str='',min_price:float=0,max_price:float=100000,sort:str='popular',s:Session=Depends(db)):
 query=s.query(Product).join(User).filter(User.approved==True,Product.price>=min_price,Product.price<=max_price)
 if q: query=query.filter((Product.name.contains(q))|(Product.description.contains(q))|(Product.category.contains(q)))
 if category: query=query.filter(Product.category==category)
 if sort=='price_low':query=query.order_by(Product.price)
 elif sort=='price_high':query=query.order_by(Product.price.desc())
 else: query=query.order_by(Product.popularity.desc())
 return [product_json(p) for p in query.all()]
@app.get('/api/products/{pid}')
def product(pid:int,s:Session=Depends(db)):
 p=s.get(Product,pid)
 if not p:raise HTTPException(404,'Product not found.')
 out=product_json(p);out['reviews']=[{'rating':r.rating,'comment':r.comment} for r in s.query(Review).filter_by(product_id=pid).all()];return out
@app.post('/api/products')
def add_product(b:Body,s:Session=Depends(db)):
 u=user_required(int(b.get('user_id',0)),s)
 require_active_seller(u)
 p=Product(seller_id=u.id,name=str(b.get('name','')).strip(),category=str(b.get('category','Other')),description=str(b.get('description','')),price=float(b.get('price',0)),cost=float(b.get('cost',0)),stock=int(b.get('stock',0)),image=str(b.get('image','')),made_to_order=bool(b.get('made_to_order',False)),prep_days=int(b.get('prep_days',2)))
 if not p.name or p.price<=0 or p.stock<0:raise HTTPException(400,'Enter a product name, positive price, and valid stock.')
 s.add(p);s.commit();return product_json(p)
@app.put('/api/products/{pid}')
def edit_product(pid:int,b:Body,s:Session=Depends(db)):
 u=user_required(int(b.get('user_id',0)),s);p=s.get(Product,pid)
 if not p:raise HTTPException(404,'Product not found.')
 if u.role=='seller': require_active_seller(u)
 if u.role!='admin' and (u.role!='seller' or p.seller_id!=u.id):raise HTTPException(403,'You can only edit your own products.')
 for k in ['name','category','description','price','cost','stock','image','made_to_order','prep_days']:
  if k in b: setattr(p,k,b[k])
 s.commit();return product_json(p)
@app.delete('/api/products/{pid}')
def delete_product(pid:int,user_id:int,s:Session=Depends(db)):
 u=user_required(user_id,s);p=s.get(Product,pid)
 if not p:raise HTTPException(404,'Product not found.')
 if u.role=='seller': require_active_seller(u)
 if u.role!='admin' and (u.role!='seller' or p.seller_id!=u.id):raise HTTPException(403,'You can only delete your own products.')
 s.delete(p);s.commit();return {'ok':True}
@app.post('/api/upload')
def upload(user_id:int,file:UploadFile=File(...),s:Session=Depends(db)):
 u=user_required(user_id,s)
 if u.role=='seller': require_active_seller(u)
 if file.content_type not in ['image/jpeg','image/png','image/webp']:raise HTTPException(400,'Use a JPG, PNG, or WebP image.')
 if len(data:=file.file.read())>5_000_000:raise HTTPException(400,'Image must be 5 MB or smaller.')
 name=uuid.uuid4().hex+Path(file.filename or 'image.jpg').suffix.lower();(UPLOAD/name).write_bytes(data);return {'url':f'http://localhost:8000/uploads/{name}'}
@app.post('/api/orders')
def checkout(b:Body,s:Session=Depends(db)):
 u=user_required(int(b.get('user_id',0)),s); items=b.get('items',[])
 if u.role!='buyer' or not items:raise HTTPException(400,'Sign in as a buyer and add items to your cart.')
 grouped={}
 for x in items: grouped[int(x['product_id'])]=grouped.get(int(x['product_id']),0)+int(x['quantity'])
 ps=[]
 for pid,qty in grouped.items():
  p=s.get(Product,pid)
  if not p or p.stock<qty:raise HTTPException(400,'A product is unavailable or has insufficient stock.')
  ps.append((p,qty))
 subtotal=sum(p.price*q for p,q in ps); ship=0 if subtotal>=999 else 49
 seller_ids={p.seller_id for p,q in ps}
 for seller_id in seller_ids:
  sub=sum(p.price*q for p,q in ps if p.seller_id==seller_id);o=Order(buyer_id=u.id,seller_id=seller_id,total=sub+(ship if seller_id==next(iter(seller_ids)) else 0),customer=str(b.get('customer',u.name)),phone=str(b.get('phone',u.phone)),address=str(b.get('address','')))
  for p,q in ps:
   if p.seller_id==seller_id:o.items.append(OrderItem(product_id=p.id,name=p.name,price=p.price,quantity=q));p.stock-=q;p.popularity+=q
  s.add(o)
 s.commit();return {'ok':True,'message':'Demo checkout complete. No payment was taken.','orders':[order_json(o) for o in s.query(Order).filter_by(buyer_id=u.id).order_by(Order.id.desc()).limit(len(seller_ids)).all()]}
@app.get('/api/orders')
def orders(user_id:int,s:Session=Depends(db)):
 u=user_required(user_id,s);q=s.query(Order)
 if u.role=='seller':require_active_seller(u);q=q.filter_by(seller_id=u.id)
 elif u.role=='buyer':q=q.filter_by(buyer_id=u.id)
 return [order_json(o) for o in q.order_by(Order.id.desc()).all()]
@app.patch('/api/orders/{oid}')
def set_status(oid:int,b:Body,s:Session=Depends(db)):
 u=user_required(int(b.get('user_id',0)),s);o=s.get(Order,oid)
 if not o:raise HTTPException(404,'Order not found.')
 if u.role=='seller': require_active_seller(u)
 if u.role!='admin' and (u.role!='seller' or o.seller_id!=u.id):raise HTTPException(403,'You can only manage your own orders.')
 status=str(b.get('status',''))
 if status not in ['Placed','Processing','Shipped','Delivered','Cancelled']:raise HTTPException(400,'Unknown order status.')
 o.status=status;s.commit();return order_json(o)
@app.post('/api/reviews')
def review(b:Body,s:Session=Depends(db)):
 u=user_required(int(b.get('user_id',0)),s);pid=int(b.get('product_id',0));rating=int(b.get('rating',0))
 if u.role!='buyer' or rating not in range(1,6):raise HTTPException(400,'A valid buyer and rating are required.')
 if not s.query(OrderItem).join(Order).filter(Order.buyer_id==u.id,OrderItem.product_id==pid).first():raise HTTPException(403,'Only verified purchasers can review this item.')
 r=Review(buyer_id=u.id,product_id=pid,rating=rating,comment=str(b.get('comment','')));s.add(r);s.commit();return {'ok':True}
@app.get('/api/dashboard')
def dashboard(user_id:int,s:Session=Depends(db)):
 u=user_required(user_id,s)
 if u.role=='seller': require_active_seller(u)
 if u.role=='admin':return {'users':s.query(User).count(),'sellers':s.query(User).filter_by(role='seller').count(),'pending':s.query(User).filter_by(role='seller',approved=False).count(),'products':[product_json(p) for p in s.query(Product).all()],'orders':s.query(Order).count(),'sales':sum(o.total for o in s.query(Order).all())}
 if u.role=='seller':
  ps=s.query(Product).filter_by(seller_id=u.id).all();os=s.query(Order).filter_by(seller_id=u.id).all();return {'products':len(ps),'orders':len(os),'sales':sum(o.total for o in os),'pending':sum(o.status in ['Placed','Processing'] for o in os),'inventory':sum(p.stock for p in ps),'items':[product_json(p) for p in ps],'order_list':[order_json(o) for o in os],'monthly':[{'month':(datetime.utcnow()-timedelta(days=30*i)).strftime('%b'),'sales':sum(o.total for o in os if (datetime.utcnow()-o.created).days//30==i)} for i in range(5,-1,-1)]}
 progress=s.query(Progress).filter_by(user_id=u.id).all();return {'learning_complete':sum(x.complete for x in progress),'learning_total':8,'score':round(sum(x.score for x in progress)/len(progress)) if progress else 0}
@app.get('/api/admin/sellers')
def admin_sellers(user_id:int,s:Session=Depends(db)):
 admin(user_required(user_id,s));return [safe_user(u) for u in s.query(User).filter_by(role='seller').all()]
@app.patch('/api/admin/sellers/{sid}')
def approve(sid:int,b:Body,s:Session=Depends(db)):
 admin(user_required(int(b.get('user_id',0)),s));u=s.get(User,sid)
 if not u or u.role!='seller':raise HTTPException(404,'Seller not found.')
 u.approved=bool(b.get('approved',False));u.status='active' if u.approved else 'pending';s.commit();return safe_user(u)
@app.get('/api/admin/products')
def all_products(user_id:int,s:Session=Depends(db)):
 admin(user_required(user_id,s));return [product_json(p) for p in s.query(Product).all()]
@app.post('/api/learning/progress')
def learn(b:Body,s:Session=Depends(db)):
 u=user_required(int(b.get('user_id',0)),s);mid=int(b.get('module_id',0));score=int(b.get('score',0))
 row=s.query(Progress).filter_by(user_id=u.id,module_id=mid).first()
 if not row:row=Progress(user_id=u.id,module_id=mid);s.add(row)
 row.score=max(row.score if row.id else 0,score);row.complete=bool(b.get('complete',False)) or row.complete;s.commit();return {'ok':True,'complete':row.complete}
@app.get('/api/learning/progress')
def learning_progress(user_id:int,s:Session=Depends(db)):
 user_required(user_id,s);return [{'module_id':p.module_id,'score':p.score,'complete':p.complete} for p in s.query(Progress).filter_by(user_id=user_id).all()]
@app.post('/api/readiness')
def save_readiness(b:Body,s:Session=Depends(db)):
 u=user_required(int(b.get('user_id',0)),s);skills=b.get('skills',{});score=max(0,min(100,int(b.get('score',0))));row=Assessment(user_id=u.id,score=score,skills=json.dumps(skills,ensure_ascii=False));s.add(row);s.commit();return {'score':row.score,'skills':skills,'created':row.created.isoformat()}
@app.get('/api/readiness')
def get_readiness(user_id:int,s:Session=Depends(db)):
 user_required(user_id,s);row=s.query(Assessment).filter_by(user_id=user_id).order_by(Assessment.id.desc()).first();return None if not row else {'score':row.score,'skills':json.loads(row.skills),'created':row.created.isoformat()}
@app.post('/api/support')
def support(b:Body,s:Session=Depends(db)):
 row=Support(name=str(b.get('name','')),email=str(b.get('email','')),message=str(b.get('message','')))
 if not row.name or '@' not in row.email or len(row.message)<8:raise HTTPException(400,'Please enter your name, email, and a message.')
 s.add(row);s.commit();return {'ok':True,'message':'Your message has been saved.'}
