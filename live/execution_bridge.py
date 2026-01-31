"""
Live Execution Bridge
Handles the actual sending of orders to the MetaTrader 5 terminal.
"""
import MetaTrader5 as mt5
import logging

logger = logging.getLogger(__name__)

class ExecutionBridge:
    def __init__(self):
        pass

    def send_market_order(self, symbol: str, direction: int, volume: float, sl: float, tp: float, comment: str = ""):
        """
        Sends a market order to MT5
        direction: 1 for Buy, -1 for Sell
        """
        order_type = mt5.ORDER_TYPE_BUY if direction == 1 else mt5.ORDER_TYPE_SELL
        price = mt5.symbol_info_tick(symbol).ask if direction == 1 else mt5.symbol_info_tick(symbol).bid
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": order_type,
            "price": price,
            "sl": float(sl),
            "tp": float(tp),
            "deviation": 20,
            "magic": 123456,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        # Send order
        result = mt5.order_send(request)
        
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Order failed: {result.comment} (Code: {result.retcode})")
            return None
            
        logger.info(f"✅ Order Executed: {symbol} {order_type} @ {price} | SL: {sl} | TP: {tp}")
        return result.order

    def close_position(self, position_ticket: int):
        """
        Closes a specific position by ticket
        """
        position = mt5.positions_get(ticket=position_ticket)
        if not position:
            logger.error(f"Position {position_ticket} not found")
            return False
            
        pos = position[0]
        symbol = pos.symbol
        volume = pos.volume
        order_type = mt5.ORDER_TYPE_SELL if pos.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
        price = mt5.symbol_info_tick(symbol).bid if pos.type == mt5.ORDER_TYPE_BUY else mt5.symbol_info_tick(symbol).ask

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": order_type,
            "position": position_ticket,
            "price": price,
            "deviation": 20,
            "magic": 123456,
            "comment": "Close Position",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        result = mt5.order_send(request)
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Close failed: {result.comment}")
            return False
            
        logger.info(f"🛑 Position {position_ticket} Closed @ {price}")
        return True

    def close_all_positions(self) -> int:
        """
        Closes ALL open positions. Returns number of positions closed.
        """
        positions = mt5.positions_get()
        if positions is None:
            logger.error("Failed to retrieve positions from MT5 terminal during emergency shutdown.")
            return 0
        if not positions:
            logger.info("No positions to close.")
            return 0

        count = 0
        for pos in positions:
            if self.close_position(pos.ticket):
                count += 1

        logger.log(logging.WARNING if count < len(positions) else logging.INFO, f"Emergency Close: {count}/{len(positions)} positions closed.")
        return count
