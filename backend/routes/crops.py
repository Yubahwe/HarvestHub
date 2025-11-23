from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from utils.database import execute_query
from datetime import datetime

crops_bp = Blueprint('crops', __name__)

@crops_bp.route('/add', methods=['POST'])
@jwt_required()
def add_crop():
    """Add a new crop listing"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()
        
        print(f"=== ADD CROP REQUEST ===")
        print(f"User ID: {user_id}")
        print(f"Data received: {data}")
        
        # Get user info
        user_query = "SELECT * FROM users WHERE user_id = ?"
        user_result = execute_query(user_query, (user_id,))
        
        if not user_result:
            print(f"ERROR: User not found with ID {user_id}")
            return jsonify({'error': 'User not found'}), 404
        
        user = user_result[0]
        print(f"User found: {user['name']}, type: {user['user_type']}")
        
        if user['user_type'] != 'farmer':
            print(f"ERROR: User is not a farmer")
            return jsonify({'error': 'Only farmers can list crops'}), 403
        
        # Get or create farmer_id and check payment status
        farmer_query = "SELECT farmer_id, has_paid, payment_expires_at FROM Farmers WHERE user_id = ?"
        farmer_result = execute_query(farmer_query, (user_id,))
        
        if not farmer_result:
            print(f"Creating new farmer entry for user_id: {user_id}")
            create_farmer_query = "INSERT INTO Farmers (user_id, has_paid) VALUES (?, 0)"
            farmer_id = execute_query(create_farmer_query, (user_id,))
            print(f"Created farmer_id: {farmer_id}")
            # New farmers need to pay
            return jsonify({'error': 'Payment required', 'payment_required': True}), 402
        else:
            farmer = farmer_result[0]
            farmer_id = farmer['farmer_id']
            print(f"Found farmer_id: {farmer_id}")
            
            # Check if payment is valid
            has_paid = farmer.get('has_paid', 0) == 1
            expires_at = farmer.get('payment_expires_at')
            
            if not has_paid or (expires_at and datetime.now() > expires_at):
                print(f"ERROR: Payment required or expired")
                return jsonify({'error': 'Payment required', 'payment_required': True}), 402
        
        # Validate required fields
        required_fields = ['product_name', 'category', 'quantity', 'unit', 'price_per_unit']
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            print(f"ERROR: Missing fields: {missing_fields}")
            return jsonify({'error': f'Missing required fields: {", ".join(missing_fields)}'}), 422
        
        # Validate numeric fields
        try:
            quantity = float(data['quantity'])
            price_per_unit = float(data['price_per_unit'])
            
            if quantity <= 0 or price_per_unit <= 0:
                print(f"ERROR: Invalid values - quantity: {quantity}, price: {price_per_unit}")
                return jsonify({'error': 'Quantity and price must be greater than 0'}), 422
        except (ValueError, TypeError) as e:
            print(f"ERROR: Invalid number format: {e}")
            return jsonify({'error': 'Quantity and price must be valid numbers'}), 422
        
        # Insert crop
        print(f"Inserting crop into database...")
        crop_query = """
        INSERT INTO crops (farmer_id, crop_name, category, quantity, unit, price, location, status, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        crop_params = (
            farmer_id,
            data['product_name'],
            data['category'],
            quantity,
            data['unit'],
            price_per_unit,
            user.get('location', ''),
            'active',
            data.get('description', '')
        )
        
        print(f"Crop params: {crop_params}")
        crop_id = execute_query(crop_query, crop_params)
        
        if crop_id:
            print(f"SUCCESS! Crop created with ID: {crop_id}")
            return jsonify({
                'message': 'Crop listed successfully',
                'crop_id': crop_id
            }), 201
        else:
            print("ERROR: Failed to create crop - no ID returned")
            return jsonify({'error': 'Failed to create crop listing'}), 500
    
    except Exception as e:
        print(f"EXCEPTION in add_crop: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@crops_bp.route('/my-crops', methods=['GET'])
@jwt_required()
def get_my_crops():
    """Get all crops for the logged-in farmer"""
    try:
        user_id = int(get_jwt_identity())
        print(f"Fetching crops for user_id: {user_id}")
        
        # Get user info
        user_query = "SELECT * FROM users WHERE user_id = ?"
        user_result = execute_query(user_query, (user_id,))
        
        if not user_result:
            return jsonify({'error': 'User not found'}), 404
        
        user = user_result[0]
        
        if user['user_type'] != 'farmer':
            return jsonify({'error': 'Only farmers can access this endpoint'}), 403
        
        # Get farmer's crops
        crops_query = """
        SELECT c.*, f.farmer_id, u.name as farmer_name, u.phone, u.location
        FROM crops c
        JOIN Farmers f ON c.farmer_id = f.farmer_id
        JOIN users u ON f.user_id = u.user_id
        WHERE f.user_id = ?
        ORDER BY c.date_posted DESC
        """
        
        crops = execute_query(crops_query, (user_id,))
        
        # Transform to match frontend expectations
        if crops:
            for crop in crops:
                crop['product_name'] = crop.get('crop_name', '')
                crop['price_per_unit'] = crop.get('price', 0)
                crop['product_id'] = crop.get('crop_id', 0)
                crop['created_at'] = crop.get('date_posted', '')
        
        print(f"Found {len(crops) if crops else 0} crops")
        
        return jsonify({
            'message': 'Crops retrieved successfully',
            'crops': crops if crops else []
        }), 200
    
    except Exception as e:
        print(f"Error fetching crops: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@crops_bp.route('/all', methods=['GET'])
def get_all_crops():
    """Get all active crops for marketplace (public endpoint for buyers)"""
    try:
        print(f"Fetching all crops for marketplace")
        
        # Get all active crops with farmer info
        crops_query = """
        SELECT c.*, f.farmer_id, u.name as farmer_name, u.phone, u.location
        FROM crops c
        JOIN Farmers f ON c.farmer_id = f.farmer_id
        JOIN users u ON f.user_id = u.user_id
        WHERE c.status = 'active'
        ORDER BY c.date_posted DESC
        """
        
        crops = execute_query(crops_query)
        
        # Transform to match frontend expectations
        if crops:
            for crop in crops:
                crop['product_name'] = crop.get('crop_name', '')
                crop['price_per_unit'] = crop.get('price', 0)
                crop['product_id'] = crop.get('crop_id', 0)
                crop['created_at'] = crop.get('date_posted', '')
        
        print(f"Found {len(crops) if crops else 0} active crops for marketplace")
        
        return jsonify({
            'message': 'Crops retrieved successfully',
            'crops': crops if crops else []
        }), 200
    
    except Exception as e:
        print(f"Error fetching all crops: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@crops_bp.route('/<int:crop_id>', methods=['PUT'])
@jwt_required()
def update_crop(crop_id):
    """Update a crop listing"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()
        
        print(f"=== UPDATE CROP REQUEST ===")
        print(f"Crop ID: {crop_id}")
        print(f"User ID: {user_id}")
        print(f"Data: {data}")
        
        # Get crop and verify ownership
        crop_query = """
        SELECT c.*, f.user_id
        FROM crops c
        JOIN Farmers f ON c.farmer_id = f.farmer_id
        WHERE c.crop_id = ?
        """
        crop_result = execute_query(crop_query, (crop_id,))
        
        if not crop_result:
            print(f"ERROR: Crop {crop_id} not found")
            return jsonify({'error': 'Crop not found'}), 404
        
        crop = crop_result[0]
        
        if crop['user_id'] != user_id:
            print(f"ERROR: Unauthorized")
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Validate and update
        update_query = """
        UPDATE crops 
        SET crop_name = ?, category = ?, quantity = ?, unit = ?, price = ?, description = ?
        WHERE crop_id = ?
        """
        
        update_params = (
            data.get('product_name', crop['crop_name']),
            data.get('category', crop['category']),
            float(data.get('quantity', crop['quantity'])),
            data.get('unit', crop['unit']),
            float(data.get('price_per_unit', crop['price'])),
            data.get('description', crop.get('description', '')),
            crop_id
        )
        
        execute_query(update_query, update_params)
        
        print(f"✅ Crop {crop_id} updated successfully")
        return jsonify({'message': 'Crop updated successfully'}), 200
    
    except Exception as e:
        print(f"Error updating crop: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@crops_bp.route('/<int:crop_id>', methods=['DELETE'])
@jwt_required()
def delete_crop(crop_id):
    """Delete a crop listing"""
    try:
        user_id = int(get_jwt_identity())
        print(f"Delete crop {crop_id} requested by user {user_id}")
        
        # Get crop and verify ownership
        crop_query = """
        SELECT c.*, f.user_id
        FROM crops c
        JOIN Farmers f ON c.farmer_id = f.farmer_id
        WHERE c.crop_id = ?
        """
        crop_result = execute_query(crop_query, (crop_id,))
        
        if not crop_result:
            print(f"ERROR: Crop {crop_id} not found")
            return jsonify({'error': 'Crop not found'}), 404
        
        crop = crop_result[0]
        print(f"Crop owner user_id: {crop['user_id']}, requester user_id: {user_id}")
        
        if crop['user_id'] != user_id:
            print(f"ERROR: Unauthorized")
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Delete crop
        delete_query = "DELETE FROM crops WHERE crop_id = ?"
        execute_query(delete_query, (crop_id,))
        
        print(f"✅ Crop {crop_id} deleted successfully")
        return jsonify({'message': 'Crop deleted successfully'}), 200
    
    except Exception as e:
        print(f"Error deleting crop: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@crops_bp.route('/<int:crop_id>/mark-sold', methods=['PUT'])
@jwt_required()
def mark_crop_sold(crop_id):
    """Mark a crop as sold"""
    try:
        user_id = int(get_jwt_identity())
        print(f"Mark sold crop {crop_id} requested by user {user_id}")
        
        # Get crop and verify ownership
        crop_query = """
        SELECT c.*, f.user_id
        FROM crops c
        JOIN Farmers f ON c.farmer_id = f.farmer_id
        WHERE c.crop_id = ?
        """
        crop_result = execute_query(crop_query, (crop_id,))
        
        if not crop_result:
            print(f"ERROR: Crop {crop_id} not found")
            return jsonify({'error': 'Crop not found'}), 404
        
        crop = crop_result[0]
        
        if crop['user_id'] != user_id:
            print(f"ERROR: Unauthorized")
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Mark as sold
        update_query = "UPDATE crops SET status = 'sold' WHERE crop_id = ?"
        execute_query(update_query, (crop_id,))
        
        print(f"✅ Crop {crop_id} marked as sold")
        return jsonify({'message': 'Crop marked as sold successfully'}), 200
    
    except Exception as e:
        print(f"Error marking crop as sold: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500