# Create new file: backend/routes/payments.py

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from utils.database import execute_query
from datetime import datetime, timedelta
import random
import string

payments_bp = Blueprint('payments', __name__)

# Configuration
LISTING_FEE = 5000  # Rwf
PAYMENT_VALIDITY_DAYS = 30

def generate_transaction_ref():
    """Generate a random transaction reference"""
    return 'TXN' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))


@payments_bp.route('/check-status', methods=['GET'])
@jwt_required()
def check_payment_status():
    """Check if farmer has paid listing fee"""
    try:
        user_id = int(get_jwt_identity())
        
        # Get farmer info
        farmer_query = """
        SELECT f.farmer_id, f.has_paid, f.payment_expires_at
        FROM Farmers f
        WHERE f.user_id = ?
        """
        farmer_result = execute_query(farmer_query, (user_id,))
        
        if not farmer_result:
            # Create farmer entry if doesn't exist
            create_farmer_query = "INSERT INTO Farmers (user_id, has_paid) VALUES (?, 0)"
            execute_query(create_farmer_query, (user_id,))
            return jsonify({
                'has_paid': False,
                'payment_required': True,
                'amount': LISTING_FEE
            }), 200
        
        farmer = farmer_result[0]
        
        # Check if payment is still valid
        has_paid = farmer.get('has_paid', 0) == 1
        expires_at = farmer.get('payment_expires_at')
        
        if has_paid and expires_at:
            if datetime.now() > expires_at:
                # Payment expired
                update_query = "UPDATE Farmers SET has_paid = 0 WHERE user_id = ?"
                execute_query(update_query, (user_id,))
                has_paid = False
        
        return jsonify({
            'has_paid': has_paid,
            'payment_required': not has_paid,
            'amount': LISTING_FEE,
            'expires_at': expires_at.isoformat() if expires_at else None
        }), 200
    
    except Exception as e:
        print(f"Error checking payment status: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@payments_bp.route('/process-momo', methods=['POST'])
@jwt_required()
def process_momo_payment():
    """Process Mobile Money payment (simulated)"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()
        
        phone_number = data.get('phone_number')
        
        if not phone_number:
            return jsonify({'error': 'Phone number is required'}), 400
        
        # Validate phone number format (Rwanda: 07X XXX XXXX)
        if not phone_number.startswith('07') or len(phone_number) != 10:
            return jsonify({'error': 'Invalid phone number. Use format: 07XXXXXXXX'}), 400
        
        # Generate transaction reference
        transaction_ref = generate_transaction_ref()
        
        # Simulate payment processing
        # In production, you'd integrate with actual MoMo API
        print(f"=== SIMULATED MOMO PAYMENT ===")
        print(f"User: {user_id}")
        print(f"Phone: {phone_number}")
        print(f"Amount: {LISTING_FEE} Rwf")
        print(f"Transaction: {transaction_ref}")
        
        # Record payment
        payment_query = """
        INSERT INTO payments (user_id, amount, payment_method, phone_number, 
                             transaction_reference, status, payment_type)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        payment_params = (
            user_id,
            LISTING_FEE,
            'momo',
            phone_number,
            transaction_ref,
            'completed',
            'listing_fee'
        )
        
        payment_id = execute_query(payment_query, payment_params)
        
        # Update farmer payment status
        expiry_date = datetime.now() + timedelta(days=PAYMENT_VALIDITY_DAYS)
        update_farmer_query = """
        UPDATE Farmers 
        SET has_paid = 1, payment_expires_at = ?
        WHERE user_id = ?
        """
        execute_query(update_farmer_query, (expiry_date, user_id))
        
        print(f"✅ Payment completed successfully!")
        
        return jsonify({
            'message': 'Payment completed successfully!',
            'transaction_reference': transaction_ref,
            'amount': LISTING_FEE,
            'valid_until': expiry_date.isoformat()
        }), 200
    
    except Exception as e:
        print(f"Error processing MoMo payment: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@payments_bp.route('/process-card', methods=['POST'])
@jwt_required()
def process_card_payment():
    """Process Credit/Debit Card payment (simulated)"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()
        
        card_number = data.get('card_number')
        card_name = data.get('card_name')
        expiry = data.get('expiry')
        cvv = data.get('cvv')
        
        # Validate card details
        if not all([card_number, card_name, expiry, cvv]):
            return jsonify({'error': 'All card details are required'}), 400
        
        if len(card_number.replace(' ', '')) != 16:
            return jsonify({'error': 'Invalid card number'}), 400
        
        if len(cvv) != 3:
            return jsonify({'error': 'Invalid CVV'}), 400
        
        # Generate transaction reference
        transaction_ref = generate_transaction_ref()
        
        # Simulate payment processing
        # In production, you'd integrate with payment gateway (Stripe, Flutterwave, etc.)
        print(f"=== SIMULATED CARD PAYMENT ===")
        print(f"User: {user_id}")
        print(f"Card: **** **** **** {card_number[-4:]}")
        print(f"Name: {card_name}")
        print(f"Amount: {LISTING_FEE} Rwf")
        print(f"Transaction: {transaction_ref}")
        
        # Record payment
        payment_query = """
        INSERT INTO payments (user_id, amount, payment_method, 
                             transaction_reference, status, payment_type)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        payment_params = (
            user_id,
            LISTING_FEE,
            'card',
            transaction_ref,
            'completed',
            'listing_fee'
        )
        
        payment_id = execute_query(payment_query, payment_params)
        
        # Update farmer payment status
        expiry_date = datetime.now() + timedelta(days=PAYMENT_VALIDITY_DAYS)
        update_farmer_query = """
        UPDATE Farmers 
        SET has_paid = 1, payment_expires_at = ?
        WHERE user_id = ?
        """
        execute_query(update_farmer_query, (expiry_date, user_id))
        
        print(f"✅ Payment completed successfully!")
        
        return jsonify({
            'message': 'Payment completed successfully!',
            'transaction_reference': transaction_ref,
            'amount': LISTING_FEE,
            'valid_until': expiry_date.isoformat()
        }), 200
    
    except Exception as e:
        print(f"Error processing card payment: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@payments_bp.route('/history', methods=['GET'])
@jwt_required()
def get_payment_history():
    """Get payment history for the logged-in farmer"""
    try:
        user_id = int(get_jwt_identity())
        
        payments_query = """
        SELECT payment_id, amount, payment_method, phone_number, 
               transaction_reference, status, payment_type, created_at
        FROM payments
        WHERE user_id = ?
        ORDER BY created_at DESC
        """
        
        payments = execute_query(payments_query, (user_id,))
        
        return jsonify({
            'message': 'Payment history retrieved',
            'payments': payments if payments else []
        }), 200
    
    except Exception as e:
        print(f"Error fetching payment history: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500