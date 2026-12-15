import re
from app.services.sizes import DIGITS
from flask import Blueprint, abort, current_app, jsonify, render_template, request, url_for
from app.services.catalog import FREE, hidden
from app.models import Product
from app.routes.shop import normalize
from app.services.style import COLORS, LOOKS, OpenAIProvider, estimate, suggestions
from app.services.limits import limit

stylist = Blueprint('stylist', __name__)


@stylist.route('/style', methods=['GET', 'POST'])
def style():
    config = current_app.config
    provider = config.get('AI_PROVIDER')
    if not provider and config.get('AI_API_KEY'):
        provider = OpenAIProvider(config['AI_API_KEY'], config['AI_MODEL'])
    if request.method == 'GET':
        return render_template('style.html', enabled=bool(provider))
    limit('style', 10)
    q = normalize(request.form.get('question', ''))
    if not 2 <= len(q) <= 400:
        abort(400)
    h, w = request.form.get('height'), request.form.get('weight')
    fit = request.form.get('fit', type=int, default=0)
    size = None
    if h or w:
        if not (h and w and h.isdecimal() and w.isdecimal() and max(len(h), len(w)) <= 3
                and 130 <= int(h) <= 220 and 35 <= int(w) <= 200 and fit in (-1, 0, 1)):
            abort(400)
        size = estimate(int(h), int(w), fit)
    products = Product.query.filter(Product.is_active, Product.stock > 0, Product.category.not_in(hidden())).all()
    topics = ['کلاه', 'کمربند', 'جوراب', 'شال', 'روسری', 'کیف', 'اکسسوری', 'دستبند', 'لباس', 'سایز', 'استایل', 'رنگ', 'پوش', 'شلوار', 'مانتو', 'پیراهن', 'ست ', *COLORS, *LOOKS]
    if not any(k in q for k in topics) and not any(p.name in q for p in products):
        return jsonify(mode='راهنما', answer='فقط درباره پوشاک، سایز و محصولات فروشگاه بپرسید.', items=[])
    requested = re.search(r'\b(x{0,4}[sl]|m)\b|(?:سایز|اندازه)\s*(\d{1,3})\b', q.translate(DIGITS))
    if requested:
        size = (requested[1] or requested[2]).upper()
        products = [p for p in products if p.size.upper() == size]
    elif size:
        products = [p for p in products if p.size.upper() in (size, FREE) or p.category in ("کمربند", "کیف", "شال و روسری", "اکسسوری")]
    mode, answer, chosen = suggestions(q, size, products, provider)
    return jsonify(mode=mode, answer=answer, items=[
        dict(name=f'{p.name} · {p.color} {p.size}', url=url_for('shop.product_detail', product_id=p.id))
        for p in chosen])
