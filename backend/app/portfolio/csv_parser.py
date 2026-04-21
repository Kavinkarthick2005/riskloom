import io
import pandas as pd
from dateutil import parser
from typing import List, Dict, Any, Optional
from app.market.client import MarketDataService

class CSVParser:
    """
    Parses and validates portfolio CSV files for RiskLoom.
    Format: symbol, quantity, avg_buy_price, purchase_date
    """
    async def parse_and_validate(
        self, 
        file_bytes: bytes, 
        existing_holdings: Dict[str, Dict[str, Any]], 
        market_service: MarketDataService
    ) -> Dict[str, Any]:
        try:
            df = pd.read_csv(io.BytesIO(file_bytes))
        except Exception as e:
            return {
                "valid_rows": [],
                "invalid_rows": [{"row_num": 0, "data": {}, "error": f"Failed to parse CSV: {str(e)}"}],
                "valid_count": 0,
                "invalid_count": 1
            }

        required_columns = {"symbol", "quantity", "avg_buy_price", "purchase_date"}
        if not required_columns.issubset(df.columns):
            missing = required_columns - set(df.columns)
            return {
                "valid_rows": [],
                "invalid_rows": [{"row_num": 0, "data": {}, "error": f"Missing columns: {', '.join(missing)}"}],
                "valid_count": 0,
                "invalid_count": 1
            }

        valid_rows: Dict[str, Dict[str, Any]] = {}
        invalid_rows: List[Dict[str, Any]] = []
        
        # We use a copy of existing_holdings to track merges including new CSV data
        # This allows merging duplicates within the CSV AND with existing portfolio data
        merged_data = {symbol: data.copy() for symbol, data in existing_holdings.items()}
        symbols_processed_in_csv = set()

        for index, row in df.iterrows():
            row_num = index + 1
            data = row.to_dict()
            try:
                # 1. Symbol validation
                symbol = str(data.get("symbol", "")).strip().upper()
                if not symbol:
                    raise ValueError("Symbol cannot be empty")

                # 2. Quantity validation
                try:
                    quantity = float(data.get("quantity"))
                    if quantity <= 0:
                        raise ValueError("Quantity must be positive")
                except (TypeError, ValueError):
                    raise ValueError("Quantity must be a positive number")

                # 3. Avg Buy Price validation
                try:
                    price = float(data.get("avg_buy_price"))
                    if price <= 0:
                        raise ValueError("Average buy price must be positive")
                except (TypeError, ValueError):
                    raise ValueError("Average buy price must be a positive number")

                # 4. Purchase Date validation
                try:
                    p_date = str(data.get("purchase_date", ""))
                    parsed_date = parser.parse(p_date).date()
                except Exception:
                    raise ValueError(f"Invalid date format: {data.get('purchase_date')}")

                # 5. Symbol existence check via Market Service
                try:
                    await market_service.get_quote(symbol)
                except Exception:
                    raise ValueError(f"Unknown symbol: {symbol}")

                # 6. Duplicate handling (Merge logic)
                if symbol in merged_data:
                    existing = merged_data[symbol]
                    old_qty = existing["quantity"]
                    old_price = existing["avg_buy_price"]
                    
                    new_total_qty = old_qty + quantity
                    new_weighted_price = ((old_qty * old_price) + (quantity * price)) / new_total_qty
                    
                    merged_data[symbol].update({
                        "quantity": new_total_qty,
                        "avg_buy_price": new_weighted_price,
                        "purchase_date": parsed_date.isoformat()
                    })
                else:
                    merged_data[symbol] = {
                        "symbol": symbol,
                        "quantity": quantity,
                        "avg_buy_price": price,
                        "purchase_date": parsed_date.isoformat()
                    }
                
                symbols_processed_in_csv.add(symbol)

            except Exception as e:
                invalid_rows.append({
                    "row_num": row_num,
                    "data": data,
                    "error": str(e)
                })

        # Return only the rows that were actually touched by the CSV
        # (either new symbols or existing symbols that were merged)
        final_valid_rows = [merged_data[s] for s in symbols_processed_in_csv]

        return {
            "valid_rows": final_valid_rows,
            "invalid_rows": invalid_rows,
            "valid_count": len(final_valid_rows),
            "invalid_count": len(invalid_rows)
        }
