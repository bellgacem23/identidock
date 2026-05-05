from flask import Flask, Response, request, abort
import requests
import hashlib
import redis

app = Flask(__name__)
cache = redis.StrictRedis(host='redis', port=6379, db=0)
salt = "UNIQUE_SALT"
default_name = 'Joe Bloggs'


@app.route('/', methods=['GET', 'POST'])
def mainpage():
    name = default_name
    if request.method == 'POST':
        name = request.form.get('name', default_name)
    salted_name = salt + name
    name_hash = hashlib.sha256(salted_name.encode()).hexdigest()
    header = '<html><head><title>Identidock</title></head><body>'
    body = '''<form method="POST">
                Hello <input type="text" name="name" value="{0}">
                <input type="submit" value="submit">
                </form>
                <p>You look like a:
                <img src="/monster/{1}"/>
                '''.format(name, name_hash)
    footer = '</body></html>'
    return header + body + footer


@app.route('/monster/<name>')
def get_identicon(name):
    try:
        image = cache.get(name)
    except Exception as e:
        image = None
        print("Redis error:", e, flush=True)

    if image:
        return Response(image, mimetype='image/png')

    print("Cache miss for", name, flush=True)
    try:
        r = requests.get(f'http://dnmonster:8080/monster/{name}?size=80', timeout=5)
        r.raise_for_status()
    except requests.RequestException as e:
        print("Error fetching identicon:", e, flush=True)
        abort(502, description="Upstream identicon service error")

    image = r.content
    try:
        cache.set(name, image)
    except Exception as e:
        print("Redis set error:", e, flush=True)

    return Response(image, mimetype='image/png')


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=9090)