from utils.database import execute_query

class Crop:
    @staticmethod
    def create_crop(farmer_id, product_name, category, quantity, unit, price_per_unit, description=None):
        """Create a new crop listing"""
        query = """
        INSERT INTO crops (farmer_id, crop_name, category, quantity, unit, price, location, status, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        # Default location to empty string or get from user
        params = (farmer_id, product_name, category, quantity, unit, price_per_unit, '', 'active', description)
        
        try:
            crop_id = execute_query(query, params)
            print(f"Crop created with ID: {crop_id}")
            return crop_id
        except Exception as e:
            print(f"Error creating crop: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    @staticmethod
    def get_farmer_crops(user_id):
        """Get all crops for a specific farmer"""
        query = """
        SELECT c.*, f.farmer_id, u.name as farmer_name, u.phone, u.location
        FROM crops c
        JOIN Farmers f ON c.farmer_id = f.farmer_id
        JOIN users u ON f.user_id = u.user_id
        WHERE f.user_id = ?
        ORDER BY c.date_posted DESC
        """
        try:
            crops = execute_query(query, (user_id,))
            # Transform to match frontend expectations
            if crops:
                for crop in crops:
                    crop['product_name'] = crop.get('crop_name', '')
                    crop['price_per_unit'] = crop.get('price', 0)
                    crop['product_id'] = crop.get('crop_id', 0)
                    crop['created_at'] = crop.get('date_posted', '')
            return crops if crops else []
        except Exception as e:
            print(f"Error fetching crops: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    @staticmethod
    def get_all_crops(filters=None):
        """Get all available crops with optional filters"""
        query = """
        SELECT c.*, f.farmer_id, u.name as farmer_name, u.phone, u.location
        FROM crops c
        JOIN Farmers f ON c.farmer_id = f.farmer_id
        JOIN users u ON f.user_id = u.user_id
        WHERE c.status = 'active'
        """
        params = []
        
        if filters:
            if filters.get('category'):
                query += " AND c.category = ?"
                params.append(filters['category'])
            if filters.get('location'):
                query += " AND (c.location LIKE ? OR u.location LIKE ?)"
                params.append(f"%{filters['location']}%")
                params.append(f"%{filters['location']}%")
            if filters.get('max_price'):
                query += " AND c.price <= ?"
                params.append(filters['max_price'])
        
        query += " ORDER BY c.date_posted DESC"
        
        try:
            crops = execute_query(query, tuple(params))
            # Transform to match frontend expectations
            if crops:
                for crop in crops:
                    crop['product_name'] = crop.get('crop_name', '')
                    crop['price_per_unit'] = crop.get('price', 0)
                    crop['product_id'] = crop.get('crop_id', 0)
                    crop['created_at'] = crop.get('date_posted', '')
            return crops if crops else []
        except Exception as e:
            print(f"Error fetching all crops: {e}")
            return []
    
    @staticmethod
    def get_crop_by_id(crop_id):
        """Get a single crop by ID"""
        query = """
        SELECT c.*, f.user_id, u.name as farmer_name, u.phone, u.location
        FROM crops c
        JOIN Farmers f ON c.farmer_id = f.farmer_id
        JOIN users u ON f.user_id = u.user_id
        WHERE c.crop_id = ?
        """
        try:
            crops = execute_query(query, (crop_id,))
            return crops[0] if crops else None
        except Exception as e:
            print(f"Error fetching crop: {e}")
            return None
    
    @staticmethod
    def update_crop(crop_id, user_id, updates):
        """Update a crop listing"""
        # Verify ownership
        crop = Crop.get_crop_by_id(crop_id)
        if not crop or crop['user_id'] != user_id:
            return False
        
        # Build dynamic update query
        set_clause = []
        params = []
        
        if 'product_name' in updates:
            set_clause.append("crop_name = ?")
            params.append(updates['product_name'])
        if 'quantity' in updates:
            set_clause.append("quantity = ?")
            params.append(updates['quantity'])
        if 'price_per_unit' in updates:
            set_clause.append("price = ?")
            params.append(updates['price_per_unit'])
        if 'description' in updates:
            set_clause.append("description = ?")
            params.append(updates['description'])
        if 'category' in updates:
            set_clause.append("category = ?")
            params.append(updates['category'])
        
        if not set_clause:
            return False
        
        params.append(crop_id)
        query = f"UPDATE crops SET {', '.join(set_clause)} WHERE crop_id = ?"
        
        try:
            execute_query(query, tuple(params))
            return True
        except Exception as e:
            print(f"Error updating crop: {e}")
            return False
    
    @staticmethod
    def delete_crop(crop_id, user_id):
        """Delete a crop listing"""
        # Verify ownership
        crop = Crop.get_crop_by_id(crop_id)
        if not crop or crop['user_id'] != user_id:
            return False
        
        query = "DELETE FROM crops WHERE crop_id = ?"
        try:
            execute_query(query, (crop_id,))
            return True
        except Exception as e:
            print(f"Error deleting crop: {e}")
            return False
    
    @staticmethod
    def mark_as_sold(crop_id, user_id):
        """Mark crop as sold"""
        # Verify ownership
        crop = Crop.get_crop_by_id(crop_id)
        if not crop or crop['user_id'] != user_id:
            return False
        
        query = "UPDATE crops SET status = 'sold' WHERE crop_id = ?"
        try:
            execute_query(query, (crop_id,))
            return True
        except Exception as e:
            print(f"Error marking crop as sold: {e}")
            return False