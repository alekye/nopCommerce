import json, base64, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
def b64(rel):
    with open(os.path.join(BASE, rel),'rb') as f:
        return base64.b64encode(f.read()).decode()

def esc(s):
    return (s or '').replace("\\","\\\\").replace("'","\\'")

out = []
w = out.append

w("SET NAMES utf8mb4;");
w("SET SESSION group_concat_max_len=1000000;")
w("START TRANSACTION;")

pics = {}   # key -> variable name
def add_pic(key, relpath, mime, seo, alt):
    w(f"INSERT INTO Picture (MimeType,SeoFilename,AltAttribute,TitleAttribute,IsNew,VirtualPath) VALUES ('{mime}','{esc(seo)}','{esc(alt)}','{esc(alt)}',0,NULL);")
    w(f"SET @pic_{key} := LAST_INSERT_ID();")
    w(f"INSERT INTO PictureBinary (PictureId,BinaryData) VALUES (@pic_{key}, FROM_BASE64('{b64(relpath)}'));")
    pics[key] = f"@pic_{key}"

# ---------- pictures ----------
add_pic('slider1','sliders/0000290.jpeg','image/jpeg','traction-slider-1','Traction slider 1')
add_pic('slider2','sliders/0000291.jpeg','image/jpeg','traction-slider-2','Traction slider 2')
add_pic('banner','banner/0000517.jpeg','image/jpeg','traction-footer-banner','Traction banner')
add_pic('logo','logo/0000521_logo.png','image/png','traction-logo','Traction logo')

cat_imgs = {
    'autobody-parts': ('categories/0000252_autobody-parts_390.jpeg','Autobody Parts'),
    'suspension-and-breaks': ('categories/0000256_suspension-and-breaks_390.jpeg','Suspension and Breaks'),
    'engine-and-drivetrain': ('categories/0000260_engine-and-drivetrain_390.jpeg','Engine and Drivetrain'),
}
for slug,(rel,alt) in cat_imgs.items():
    add_pic('cat_'+slug.replace('-','_'), rel, 'image/jpeg', slug, alt)

manuf_imgs = {
    'honda': ('manufacturers/0000277_honda_350.png','Honda'),
    'audi': ('manufacturers/0000278_audi_350.png','Audi'),
    'mercedes-benz': ('manufacturers/0000279_mercedes-benz_350.png','Mercedes-Benz'),
    'lexus': ('manufacturers/0000280_lexus_350.png','Lexus'),
    'mitsubishi': ('manufacturers/0000289_mitsubishi_350.png','Mitsubishi'),
    'volkswagen': ('manufacturers/0000288_volkswagen_350.png','Volkswagen'),
}
for slug,(rel,alt) in manuf_imgs.items():
    add_pic('man_'+slug.replace('-','_'), rel, 'image/png', slug, alt)

products = json.load(open(os.path.join(BASE,'products.json')))
for p in products:
    key = 'prod_%02d' % p['no']
    add_pic(key, 'products/'+p['picture'], 'image/jpeg', p['slug'], p['name'])

# ---------- categories ----------
w("SET @catcols := (SELECT GROUP_CONCAT(CONCAT('`',COLUMN_NAME,'`')) FROM information_schema.columns WHERE table_schema=DATABASE() AND TABLE_NAME='Category' AND COLUMN_NAME<>'Id');")
w("SET @catsql := CONCAT('INSERT INTO Category (',@catcols,') SELECT ',@catcols,' FROM Category WHERE Id=1');")

cat_ids = {}
name_to_slug = {}
tree = [
    # (slug, name, parent_slug, show_home, order, pic_key)
    ('autobody-parts','Autobody Parts',None,1,1,'@pic_cat_autobody_parts'),
    ('suspension-and-breaks','Suspension and Breaks',None,1,2,'@pic_cat_suspension_and_breaks'),
    ('engine-and-drivetrain','Engine and Drivetrain',None,1,3,'@pic_cat_engine_and_drivetrain'),
    ('tyres-and-wheels','Tyres and Wheels',None,0,4,'0'),
    ('lights','Lights','autobody-parts',0,1,'0'),
    ('bumpers','Bumpers','autobody-parts',0,2,'0'),
    ('hoods','Hoods','autobody-parts',0,3,'0'),
    ('breaks','Breaks','suspension-and-breaks',0,1,'0'),
    ('suspension','Suspension','suspension-and-breaks',0,2,'0'),
    ('exhaust','Exhaust','suspension-and-breaks',0,3,'0'),
    ('turbo-comperssors','Turbo Comperessors','engine-and-drivetrain',0,1,'0'),
    ('intercoolers','Intercoolers','engine-and-drivetrain',0,2,'0'),
    ('carborators','Carborators','engine-and-drivetrain',0,3,'0'),
]
for slug,name,parent,show,order,pic in tree:
    var = 'cat_'+slug.replace('-','_')
    w(f"PREPARE st FROM @catsql; EXECUTE st; DEALLOCATE PREPARE st;")
    w(f"SET @{var} := LAST_INSERT_ID();")
    parent_expr = f"@{'cat_'+parent.replace('-','_')}" if parent else "0"
    w(f"UPDATE Category SET Name='{esc(name)}', ParentCategoryId={parent_expr}, ShowOnHomepage={show}, Published=1, Deleted=0, DisplayOrder={order}, PictureId={pic}, CreatedOnUtc=UTC_TIMESTAMP(6), UpdatedOnUtc=UTC_TIMESTAMP(6), PageSize=6, PriceRangeFiltering=0, ManuallyPriceRange=0, PriceFrom=0, PriceTo=0 WHERE Id=@{var};")
    w(f"INSERT INTO UrlRecord (EntityName,Slug,EntityId,IsActive,LanguageId) VALUES ('Category','{slug}',@{var},1,1);")
    cat_ids[slug]=f"@{var}"
    name_to_slug[name]=slug

# ---------- manufacturers ----------
w("SET @mcols := (SELECT GROUP_CONCAT(CONCAT('`',COLUMN_NAME,'`')) FROM information_schema.columns WHERE table_schema=DATABASE() AND TABLE_NAME='Manufacturer' AND COLUMN_NAME<>'Id');")
w("SET @msql := CONCAT('INSERT INTO Manufacturer (',@mcols,') SELECT ',@mcols,' FROM Manufacturer WHERE Id=1');")
man_ids={}
for i,(slug,(rel,alt)) in enumerate(manuf_imgs.items(),1):
    var='man_'+slug.replace('-','_')
    w("PREPARE st FROM @msql; EXECUTE st; DEALLOCATE PREPARE st;")
    w(f"SET @{var} := LAST_INSERT_ID();")
    w(f"UPDATE Manufacturer SET Name='{esc(alt)}', Published=1, Deleted=0, DisplayOrder={i}, PictureId=@pic_{var}, CreatedOnUtc=UTC_TIMESTAMP(6), UpdatedOnUtc=UTC_TIMESTAMP(6), PageSize=6, PriceRangeFiltering=0, ManuallyPriceRange=0, PriceFrom=0, PriceTo=0 WHERE Id=@{var};")
    w(f"INSERT INTO UrlRecord (EntityName,Slug,EntityId,IsActive,LanguageId) VALUES ('Manufacturer','{slug}',@{var},1,1);")
    man_ids[slug]=f"@{var}"

# ---------- specification attributes ----------
specs = [
    ('Model', 1, ['Civic','ASX','GLA','Eclipse','CLS','GS','S2000','R8','RC F','Passat','Touareg','Driveguard','Scorpion','Eagle','Potenza','CLA']),
    ('Year', 2, ['2008','2009','2010','2011','2012','2013','2014']),
    ('Constructive Material', 3, ['Stainless Steel','Aluminum','Carbon','Titanium']),
    ('Season', 4, ['All Season','Winter']),
]
spec_opt = {}
for name, order, options in specs:
    w(f"INSERT INTO SpecificationAttribute (Name,SpecificationAttributeGroupId,DisplayOrder) VALUES ('{esc(name)}',NULL,{order});")
    w(f"SET @sa_{order} := LAST_INSERT_ID();")
    for i,opt in enumerate(options,1):
        w(f"INSERT INTO SpecificationAttributeOption (Name,ColorSquaresRgb,SpecificationAttributeId,DisplayOrder) VALUES ('{esc(opt)}',NULL,@sa_{order},{i});")
        w(f"SET @so_{order}_{i} := LAST_INSERT_ID();")
        spec_opt[(name,opt)] = f"@so_{order}_{i}"

# ---------- products ----------
w("SET @pcols := (SELECT GROUP_CONCAT(CONCAT('`',COLUMN_NAME,'`')) FROM information_schema.columns WHERE table_schema=DATABASE() AND TABLE_NAME='Product' AND COLUMN_NAME<>'Id');")
w("SET @psql := CONCAT('INSERT INTO Product (',@pcols,') SELECT ',@pcols,' FROM Product WHERE Id=1');")

for p in products:
    var='p_%02d'%p['no']
    w("PREPARE st FROM @psql; EXECUTE st; DEALLOCATE PREPARE st;")
    w(f"SET @{var} := LAST_INSERT_ID();")
    price = p['price'] or '0'
    old = p['old_price'] or '0'
    cat_name = p['category'] if p['category'] else p['category_parent']
    cat = cat_ids[name_to_slug[cat_name]]
    short = f"{p['name']} - {p['category'] or p['category_parent']}."
    w(f"""UPDATE Product SET
  Name='{esc(p['name'])}', Sku='{esc(p['slug'])}', Price={price}, OldPrice={old}, ProductCost=0,
  ShowOnHomepage={1 if p['no']<=4 else 0}, MarkAsNew=1, Published=1, Deleted=0, VisibleIndividually=1,
  ShortDescription='{esc(short)}', FullDescription='<p>{esc(short)}</p>',
  MetaTitle='{esc(p['name'])}', MetaDescription='{esc(short)}',
  StockQuantity=1000, ManageInventoryMethodId=1, IsShipEnabled=1,
  AllowCustomerReviews=1, CallForPrice=0, DisableBuyButton=0,
  CreatedOnUtc=UTC_TIMESTAMP(6), UpdatedOnUtc=UTC_TIMESTAMP(6), AdminComment='seed:demo'
WHERE Id=@{var};""")
    w(f"INSERT INTO UrlRecord (EntityName,Slug,EntityId,IsActive,LanguageId) VALUES ('Product','{p['slug']}',@{var},1,1);")
    w(f"INSERT INTO Product_Category_Mapping (CategoryId,ProductId,IsFeaturedProduct,DisplayOrder) VALUES ({cat},@{var},{1 if p['no']<=4 else 0},0);")
    w(f"INSERT INTO Product_Picture_Mapping (PictureId,ProductId,DisplayOrder) VALUES (@pic_prod_%02d,@{var},0);" % p['no'])
    for k,(sname,sval) in enumerate(p['specs'].items()):
        key = (sname, sval)
        if key not in spec_opt:
            print('MISSING OPTION:', key, file=sys.stderr); continue
        w(f"INSERT INTO Product_SpecificationAttribute_Mapping (CustomValue,ProductId,SpecificationAttributeOptionId,AttributeTypeId,AllowFiltering,ShowOnProductPage,DisplayOrder) VALUES (NULL,@{var},{spec_opt[key]},0,1,1,{k});")

w("COMMIT;")
w("SELECT 'categories', COUNT(*) FROM Category WHERE Deleted=0;")
w("SELECT 'manufacturers', COUNT(*) FROM Manufacturer WHERE Deleted=0;")
w("SELECT 'products', COUNT(*) FROM Product WHERE Deleted=0;")
w("SELECT 'pictures', COUNT(*) FROM Picture;")
w("SELECT 'specs', COUNT(*) FROM SpecificationAttribute;")

sql = "\n".join(out)
open(os.path.join(BASE,'seed.sql'),'w').write(sql)
print("generated bytes:", len(sql))
