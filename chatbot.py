from flask import Flask, render_template, request, jsonify, g, Response, stream_with_context
import os
import sqlite3
import time
import requests

BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE_DIR, 'chat.db')


def get_db():
	db = getattr(g, '_database', None)
	if db is None:
		db = g._database = sqlite3.connect(DB_PATH)
		db.row_factory = sqlite3.Row
	return db


def init_db():
	db = sqlite3.connect(DB_PATH)
	c = db.cursor()
	c.execute(
		'''CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, role TEXT, content TEXT, ts REAL)'''
	)
	db.commit()
	db.close()


app = Flask(__name__, static_folder='static', template_folder='templates')
init_db()



@app.teardown_appcontext
def close_connection(exc):
	db = getattr(g, '_database', None)
	if db:
		db.close()


@app.route('/')
def index():
	return render_template('index.html')


def _ollama_options() -> dict:
	"""Generation options in the shape Ollama expects (`num_predict`, not `max_tokens`)."""
	return {
		'num_predict': int(os.environ.get('MAX_TOKENS', '512')),
		'temperature': float(os.environ.get('TEMPERATURE', '0.2')),
	}


def call_ollama_api(prompt: str) -> str:
	"""Call a local Ollama HTTP API if available.

	Expects an Ollama daemon running (default http://127.0.0.1:11434).
	Configure with `OLLAMA_URL` and `OLLAMA_MODEL` environment variables.
	"""
	ollama_url = os.environ.get('OLLAMA_URL', 'http://127.0.0.1:11434/api/generate')
	model = os.environ.get('OLLAMA_MODEL', 'llama2')
	try:
		payload = {
			'model': model,
			'prompt': prompt,
			'stream': False,  # /api/generate streams NDJSON by default
			'options': _ollama_options(),
		}
		resp = requests.post(ollama_url, json=payload, timeout=120)
		resp.raise_for_status()
		try:
			data = resp.json()
			# Ollama responses differ by version; try common keys.
			if isinstance(data, dict):
				for k in ('text', 'response', 'result', 'output'):
					if k in data:
						v = data[k]
						if isinstance(v, list):
							return ' '.join(map(str, v))
						return str(v)
			# fallback to string body
			return str(data)
		except Exception:
			return resp.text
	except Exception as e:
		return f'(Ollama call failed: {e})'


def stream_ollama_api(prompt: str, model: str, ollama_url: str):
	"""Stream responses from Ollama HTTP streaming endpoint if available.

	Yields byte chunks to be sent to the client. Each line from Ollama is
	expected to be newline-separated JSON objects; we extract `response` fields.
	"""
	import json
	try:
		payload = {
			'model': model,
			'prompt': prompt,
			'stream': True,
			'options': _ollama_options(),
		}
		max_chars = int(os.environ.get('MAX_REPLY_CHARS', '800'))
		with requests.post(ollama_url, json=payload, stream=True, timeout=60) as resp:
			resp.raise_for_status()
			buf = ''
			total_sent = 0
			for raw in resp.iter_lines(decode_unicode=True):
				if not raw:
					continue
				line = raw.strip()
				# try parse JSON per-line
				try:
					data = json.loads(line)
					if isinstance(data, dict):
						# extract likely text fields
						val = None
						for k in ('response', 'text', 'output'):
							if k in data:
								val = data[k]
								break
						if val is None:
							# metadata-only line (e.g. the final `done` object)
							piece = ''
						else:
							if isinstance(val, list):
								piece = ' '.join(map(str, val))
							else:
								piece = str(val)
					else:
						piece = str(data)
				except Exception:
					piece = line

				# coalesce small pieces into larger chunks for smoother client updates
				buf += piece
				# flush when we have punctuation or whitespace boundary or buffer is large
				if len(buf) > 60 or buf.endswith(' ') or buf.endswith('.') or buf.endswith('?') or buf.endswith('!'):
					# enforce max char cap
					if max_chars and total_sent + len(buf) > max_chars:
						remain = max_chars - total_sent
						if remain > 0:
							yield buf[:remain]
						return
					yield buf
					total_sent += len(buf)
					buf = ''

			if buf:
				if max_chars and total_sent + len(buf) > max_chars:
					remain = max_chars - total_sent
					if remain > 0:
						yield buf[:remain]
					return
				yield buf
	except Exception as e:
		yield f'(Ollama streaming failed: {e})'


def call_gemini_api(prompt: str) -> str:
	"""Call Gemini API if configured, otherwise raise an error to allow fallbacks.

	Keep minimal: read key from `apikey.txt` or `GEMINI_API_KEY`.
	"""
	api_key = os.environ.get('GEMINI_API_KEY')
	keyfile = os.path.join(BASE_DIR, 'apikey.txt')
	if not api_key and os.path.exists(keyfile):
		try:
			with open(keyfile, 'r', encoding='utf-8') as f:
				api_key = f.read().strip()
		except Exception:
			api_key = None

	api_url = os.environ.get('GEMINI_API_URL')

	if api_key and not api_url:
		model = os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash')
		try:
			resp = requests.post(
				f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
				headers={'x-goog-api-key': api_key, 'Content-Type': 'application/json'},
				json={'contents': [{'role': 'user', 'parts': [{'text': prompt}]}]},
				timeout=30,
			)
			resp.raise_for_status()
			parts = resp.json()['candidates'][0]['content']['parts']
			return ''.join(p.get('text', '') for p in parts)
		except Exception as e:
			return f'(Gemini call failed: {e})'

	if api_key and api_url:
		try:
			headers = {
				'Authorization': f'Bearer {api_key}',
				'Content-Type': 'application/json',
			}
			payload = {'prompt': prompt}
			resp = requests.post(api_url, json=payload, headers=headers, timeout=20)
			resp.raise_for_status()
			data = resp.json()
			if isinstance(data, dict):
				return data.get('reply') or data.get('response') or data.get('text') or str(data)
			return str(data)
		except Exception as e:
			return f'(Gemini call failed: {e})'
	raise RuntimeError('Gemini not configured')


def call_model(prompt: str, engine: str = '') -> str:
	"""Unified model caller: prefer Ollama when `USE_OLLAMA` set or when Gemini is not configured.

	Behavior:
	- If `USE_OLLAMA` env is truthy, call Ollama.
	- Else try Gemini if configured.
	- Else try Ollama automatically.
	- Otherwise fallback to local echo.
	"""
	_env = os.environ.get('USE_OLLAMA')
	if engine == 'gemini':
		use_ollama = False
	elif engine == 'ollama':
		use_ollama = True
	elif _env is None:
		use_ollama = True
	else:
		use_ollama = _env.lower() in ('1', 'true', 'yes')
	if use_ollama:
		r = call_ollama_api(prompt)
		# apply truncation to non-streaming calls
		max_chars = int(os.environ.get('MAX_REPLY_CHARS', '800'))
		if max_chars and isinstance(r, str) and len(r) > max_chars:
			return r[:max_chars].rsplit('. ', 1)[0] + '...'
		return r
	# try Gemini first
	try:
		r = call_gemini_api(prompt)
		return r
	except Exception:
		# try ollama as fallback
		r = call_ollama_api(prompt)
		if r.startswith('(Ollama call failed'):
			# final fallback: echo
			return f'Echo: {prompt}'
		return r


@app.route('/api/chat', methods=['POST'])
def chat():
	j = request.get_json() or {}
	message = j.get('message', '').strip()
	if not message:
		return jsonify({'error': 'empty message'}), 400

	db = get_db()
	db.execute('INSERT INTO messages (role, content, ts) VALUES (?, ?, ?)', ('user', message, time.time()))
	db.commit()

	reply = call_model(message)

	db.execute('INSERT INTO messages (role, content, ts) VALUES (?, ?, ?)', ('assistant', reply, time.time()))
	db.commit()

	return jsonify({'reply': reply})


@app.route('/api/stream', methods=['POST'])
def chat_stream():
	j = request.get_json() or {}
	message = j.get('message', '').strip()
	engine = j.get('engine', '').strip().lower() or os.environ.get('USE_OLLAMA', '1')
	model = j.get('model', '').strip() or os.environ.get('OLLAMA_MODEL', 'llama2')
	if not message:
		return jsonify({'error': 'empty message'}), 400

	db = get_db()
	# insert user message only if it's not duplicate of last entry
	last = db.execute('SELECT role, content FROM messages ORDER BY id DESC LIMIT 1').fetchone()
	if not (last and last['role'] == 'user' and last['content'] == message):
		db.execute('INSERT INTO messages (role, content, ts) VALUES (?, ?, ?)', ('user', message, time.time()))
		db.commit()

	# If engine indicates ollama, attempt streaming from Ollama endpoint
	ollama_url = os.environ.get('OLLAMA_URL', 'http://127.0.0.1:11434/api/generate')
	try:
		if engine == 'ollama' or engine == '1' or engine == 'true':
			# quick health check to avoid starting a streaming response that will error
			try:
				ping = requests.post(ollama_url, json={'model': model, 'prompt': '', 'max_tokens': 1, 'stream': False}, timeout=3)
				ping.raise_for_status()
			except Exception:
				# skip streaming branch if Ollama isn't responsive
				raise
			def gen_ollama():
				final_text = ''
				for chunk in stream_ollama_api(message, model, ollama_url):
					# ensure chunk is text
					if isinstance(chunk, bytes):
						text = chunk.decode('utf-8', errors='replace')
					else:
						text = str(chunk)
					final_text += text
					yield text.encode('utf-8')
				# persist final (best-effort) but avoid duplicate assistant entries
				try:
					db2 = sqlite3.connect(DB_PATH)
					last_assist = db2.execute('SELECT content FROM messages WHERE role=? ORDER BY id DESC LIMIT 1', ('assistant',)).fetchone()
					if not (last_assist and last_assist[0] == final_text):
						db2.execute('INSERT INTO messages (role, content, ts) VALUES (?, ?, ?)', ('assistant', final_text, time.time()))
						db2.commit()
					db2.close()
				except Exception:
					pass
			return Response(stream_with_context(gen_ollama()), mimetype='text/plain; charset=utf-8', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})
	except Exception:
		pass

	# Fallback: non-streaming full reply
	full_reply = call_model(message, engine)
	# enforce truncation server-side for fallback replies
	max_chars = int(os.environ.get('MAX_REPLY_CHARS', '800'))
	if max_chars and isinstance(full_reply, str) and len(full_reply) > max_chars:
		full_reply = full_reply[:max_chars].rsplit('. ', 1)[0] + '...'

	def generate():
		# Stream the reply in small chunks to simulate live typing
		words = full_reply.split(' ')
		for i, w in enumerate(words):
			yield ((' ' if i else '') + w).encode('utf-8')
			time.sleep(0.04)

		# persist final reply
		try:
			db2 = sqlite3.connect(DB_PATH)
			db2.execute('INSERT INTO messages (role, content, ts) VALUES (?, ?, ?)', ('assistant', full_reply, time.time()))
			db2.commit()
			db2.close()
		except Exception:
			pass

	return Response(stream_with_context(generate()), mimetype='text/plain; charset=utf-8', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@app.route('/api/history')
def history():
	db = get_db()
	cur = db.execute('SELECT role, content, ts FROM messages ORDER BY id DESC LIMIT 50')
	rows = [dict(r) for r in cur.fetchall()]
	rows.reverse()
	return jsonify(rows)


if __name__ == '__main__':
	# ensure DB exists before first request
	try:
		init_db()
	except Exception:
		pass
	# Threaded server reduces request blocking and can improve streaming responsiveness in dev
	app.run(debug=True, host='0.0.0.0', port=5000, threaded=True, use_reloader=False)
