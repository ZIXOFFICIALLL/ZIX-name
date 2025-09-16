from flask import Flask, request, jsonify
import requests
import data_pb2
import time
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

app = Flask(__name__)

# Encryption keys
key = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
iv = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

url = "https://loginbp.ggblueshark.com/MajorModifyNickname"
freefire_version = "OB50"
jwt_api_url = "https://zix-bot.vercel.app/get"

@app.route("/name", methods=["GET"])
def change_name():
    # Get params from URL
    uid = request.args.get("uid")
    password = request.args.get("password")
    new_name = request.args.get("name")

    if not uid or not password or not new_name:
        return jsonify({"error": "uid, password and name are required"}), 400

    # Step 1: Get JWT token from API
    try:
        jwt_response = requests.get(f"{jwt_api_url}?uid={uid}&password={password}")
        
        if jwt_response.status_code != 200:
            return jsonify({"error": f"Failed to get JWT token: HTTP {jwt_response.status_code}"}), 500
        
        jwt_data = jwt_response.json()
        
        if jwt_data.get("status") != "success":
            return jsonify({"error": "API returned unsuccessful status", "api_response": jwt_data}), 500
        
        jwt_token = jwt_data.get("token")
        if not jwt_token:
            return jsonify({"error": "No token found in API response", "api_response": jwt_data}), 500
            
    except Exception as e:
        return jsonify({"error": f"Failed to get JWT token: {str(e)}"}), 500

    # Step 2: Prepare protobuf
    msg = data_pb2.Message()
    msg.data = new_name.encode("utf-8")
    msg.timestamp = int(time.time() * 1000)

    payload = msg.SerializeToString()

    # Step 3: Encrypt payload
    cipher = AES.new(key, AES.MODE_CBC, iv)
    encrypted_payload = cipher.encrypt(pad(payload, AES.block_size))

    headers = {
        "Expect": "100-continue",
        "Authorization": f"Bearer {jwt_token}",
        "X-Unity-Version": "2018.4.11f1",
        "X-GA": "v1 1",
        "ReleaseVersion": freefire_version,
        "Content-Type": "application/octet-stream",
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 11; SM-A305F Build/RP1A.200720.012)",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip"
    }

    # Step 4: Send request to change nickname
    try:
        response = requests.post(url, data=encrypted_payload, headers=headers)

        return jsonify({
            "status": "success",
            "jwt_token_obtained": True,
            "account_uid": uid,
            "new_nickname": new_name,
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "raw_content": response.content.hex(),
            "text": response.text
        })
    except Exception as e:
        return jsonify({
            "error": str(e),
            "jwt_token_obtained": True,
            "account_uid": uid,
            "new_nickname": new_name
        }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)