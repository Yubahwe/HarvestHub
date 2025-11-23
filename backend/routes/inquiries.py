# Create a new file: backend/routes/inquiries.py

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from utils.database import execute_query

inquiries_bp = Blueprint('inquiries', __name__)

@inquiries_bp.route('/send', methods=['POST'])
@jwt_required()
def send_inquiry():
    """Send an inquiry from buyer to farmer"""
    try:
        buyer_user_id = int(get_jwt_identity())
        data = request.get_json()
        
        print(f"=== SEND INQUIRY REQUEST ===")
        print(f"Buyer User ID: {buyer_user_id}")
        print(f"Data: {data}")
        
        # Validate required fields
        required_fields = ['crop_id', 'message']
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            return jsonify({'error': f'Missing required fields: {", ".join(missing_fields)}'}), 400
        
        # Get buyer info
        buyer_query = "SELECT * FROM users WHERE user_id = ?"
        buyer_result = execute_query(buyer_query, (buyer_user_id,))
        
        if not buyer_result:
            return jsonify({'error': 'Buyer not found'}), 404
        
        buyer = buyer_result[0]
        
        if buyer['user_type'] != 'buyer':
            return jsonify({'error': 'Only buyers can send inquiries'}), 403
        
        # Get crop and farmer info
        crop_query = """
        SELECT c.*, f.farmer_id, f.user_id as farmer_user_id, u.name as farmer_name
        FROM crops c
        JOIN Farmers f ON c.farmer_id = f.farmer_id
        JOIN users u ON f.user_id = u.user_id
        WHERE c.crop_id = ?
        """
        crop_result = execute_query(crop_query, (data['crop_id'],))
        
        if not crop_result:
            return jsonify({'error': 'Crop not found'}), 404
        
        crop = crop_result[0]
        
        # Insert inquiry
        inquiry_query = """
        INSERT INTO inquiries (crop_id, buyer_user_id, farmer_user_id, message, status)
        VALUES (?, ?, ?, ?, ?)
        """
        
        inquiry_params = (
            data['crop_id'],
            buyer_user_id,
            crop['farmer_user_id'],
            data['message'],
            'pending'
        )
        
        inquiry_id = execute_query(inquiry_query, inquiry_params)
        
        if inquiry_id:
            print(f"✅ Inquiry {inquiry_id} sent successfully")
            return jsonify({
                'message': 'Inquiry sent successfully',
                'inquiry_id': inquiry_id
            }), 201
        else:
            return jsonify({'error': 'Failed to send inquiry'}), 500
    
    except Exception as e:
        print(f"Error sending inquiry: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@inquiries_bp.route('/my-inquiries', methods=['GET'])
@jwt_required()
def get_my_inquiries():
    """Get all inquiries for the logged-in farmer"""
    try:
        user_id = int(get_jwt_identity())
        print(f"Fetching inquiries for farmer user_id: {user_id}")
        
        # Get user info
        user_query = "SELECT * FROM users WHERE user_id = ?"
        user_result = execute_query(user_query, (user_id,))
        
        if not user_result:
            return jsonify({'error': 'User not found'}), 404
        
        user = user_result[0]
        
        if user['user_type'] != 'farmer':
            return jsonify({'error': 'Only farmers can access this endpoint'}), 403
        
        # Get all inquiries for this farmer
        inquiries_query = """
        SELECT 
            i.*,
            c.crop_name, c.quantity, c.unit, c.price,
            u.name as buyer_name, u.phone as buyer_phone, u.location as buyer_location
        FROM inquiries i
        JOIN crops c ON i.crop_id = c.crop_id
        JOIN users u ON i.buyer_user_id = u.user_id
        WHERE i.farmer_user_id = ?
        ORDER BY i.created_at DESC
        """
        
        inquiries = execute_query(inquiries_query, (user_id,))
        
        # Transform to match frontend expectations
        if inquiries:
            for inquiry in inquiries:
                inquiry['inquiry_id'] = inquiry.get('inquiry_id', 0)
                inquiry['product_name'] = inquiry.get('crop_name', '')
                inquiry['price_per_unit'] = inquiry.get('price', 0)
                inquiry['date'] = inquiry.get('created_at', '')
        
        print(f"Found {len(inquiries) if inquiries else 0} inquiries")
        
        return jsonify({
            'message': 'Inquiries retrieved successfully',
            'inquiries': inquiries if inquiries else []
        }), 200
    
    except Exception as e:
        print(f"Error fetching inquiries: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@inquiries_bp.route('/<int:inquiry_id>/respond', methods=['PUT'])
@jwt_required()
def respond_to_inquiry(inquiry_id):
    """Farmer responds to an inquiry"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()
        
        print(f"=== RESPOND TO INQUIRY ===")
        print(f"Inquiry ID: {inquiry_id}")
        print(f"Farmer User ID: {user_id}")
        
        # Get inquiry and verify ownership
        inquiry_query = "SELECT * FROM inquiries WHERE inquiry_id = ?"
        inquiry_result = execute_query(inquiry_query, (inquiry_id,))
        
        if not inquiry_result:
            return jsonify({'error': 'Inquiry not found'}), 404
        
        inquiry = inquiry_result[0]
        
        if inquiry['farmer_user_id'] != user_id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Update inquiry with response
        update_query = """
        UPDATE inquiries 
        SET response = ?, status = ?, responded_at = GETDATE()
        WHERE inquiry_id = ?
        """
        
        update_params = (
            data.get('response', ''),
            'responded',
            inquiry_id
        )
        
        execute_query(update_query, update_params)
        
        print(f"✅ Inquiry {inquiry_id} responded successfully")
        return jsonify({'message': 'Response sent successfully'}), 200
    
    except Exception as e:
        print(f"Error responding to inquiry: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@inquiries_bp.route('/sent', methods=['GET'])
@jwt_required()
def get_sent_inquiries():
    """Get all inquiries sent by the logged-in buyer"""
    try:
        user_id = int(get_jwt_identity())
        print(f"Fetching sent inquiries for buyer user_id: {user_id}")
        
        # Get user info
        user_query = "SELECT * FROM users WHERE user_id = ?"
        user_result = execute_query(user_query, (user_id,))
        
        if not user_result:
            return jsonify({'error': 'User not found'}), 404
        
        user = user_result[0]
        
        if user['user_type'] != 'buyer':
            return jsonify({'error': 'Only buyers can access this endpoint'}), 403
        
        # Get all inquiries sent by this buyer
        inquiries_query = """
        SELECT 
            i.*,
            c.crop_name, c.quantity, c.unit, c.price,
            u.name as farmer_name, u.phone as farmer_phone, u.location as farmer_location
        FROM inquiries i
        JOIN crops c ON i.crop_id = c.crop_id
        JOIN Farmers f ON c.farmer_id = f.farmer_id
        JOIN users u ON f.user_id = u.user_id
        WHERE i.buyer_user_id = ?
        ORDER BY i.created_at DESC
        """
        
        inquiries = execute_query(inquiries_query, (user_id,))
        
        # Transform to match frontend expectations
        if inquiries:
            for inquiry in inquiries:
                inquiry['inquiry_id'] = inquiry.get('inquiry_id', 0)
                inquiry['product_name'] = inquiry.get('crop_name', '')
                inquiry['price_per_unit'] = inquiry.get('price', 0)
                inquiry['date'] = inquiry.get('created_at', '')
        
        print(f"Found {len(inquiries) if inquiries else 0} sent inquiries")
        
        return jsonify({
            'message': 'Sent inquiries retrieved successfully',
            'inquiries': inquiries if inquiries else []
        }), 200
    
    except Exception as e:
        print(f"Error fetching sent inquiries: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500