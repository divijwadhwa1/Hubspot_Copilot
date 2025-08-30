from flask import Flask, render_template, request, jsonify
import backend

app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/query', methods=['POST'])
def handle_query():
    data = request.get_json()
    user_message = data.get('message', '')
    print(f"?? Query received: {user_message}")

    if not user_message:
        return jsonify({'error': 'Please enter a valid query.'})

    try:
        result, status = backend.handle_query_direct(user_message)

        return jsonify(result), status

    except Exception as e:
        print(f"? Error: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == "__main__":
    app.run(port=5000, debug=True)
