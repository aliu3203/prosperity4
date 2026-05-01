import json
from typing import Any
import numpy as np
import math
from statistics import NormalDist

from datamodel import Listing, Observation, Order, OrderDepth, ProsperityEncoder, Symbol, Trade, TradingState


class Logger:
    def __init__(self) -> None:
        self.logs = ""
        self.max_log_length = 3750

    def print(self, *objects: Any, sep: str = " ", end: str = "\n") -> None:
        self.logs += sep.join(map(str, objects)) + end

    def flush(self, state: TradingState, orders: dict[Symbol, list[Order]], conversions: int, trader_data: str) -> None:
        base_length = len(
            self.to_json(
                [
                    self.compress_state(state, ""),
                    self.compress_orders(orders),
                    conversions,
                    "",
                    "",
                ]
            )
        )

        # We truncate state.traderData, trader_data, and self.logs to the same max. length to fit the log limit
        max_item_length = (self.max_log_length - base_length) // 3

        print(
            self.to_json(
                [
                    self.compress_state(state, self.truncate(state.traderData, max_item_length)),
                    self.compress_orders(orders),
                    conversions,
                    self.truncate(trader_data, max_item_length),
                    self.truncate(self.logs, max_item_length),
                ]
            )
        )

        self.logs = ""

    def compress_state(self, state: TradingState, trader_data: str) -> list[Any]:
        return [
            state.timestamp,
            trader_data,
            self.compress_listings(state.listings),
            self.compress_order_depths(state.order_depths),
            self.compress_trades(state.own_trades),
            self.compress_trades(state.market_trades),
            state.position,
            self.compress_observations(state.observations),
        ]

    def compress_listings(self, listings: dict[Symbol, Listing]) -> list[list[Any]]:
        compressed = []
        for listing in listings.values():
            compressed.append([listing.symbol, listing.product, listing.denomination])

        return compressed

    def compress_order_depths(self, order_depths: dict[Symbol, OrderDepth]) -> dict[Symbol, list[Any]]:
        compressed = {}
        for symbol, order_depth in order_depths.items():
            compressed[symbol] = [order_depth.buy_orders, order_depth.sell_orders]

        return compressed

    def compress_trades(self, trades: dict[Symbol, list[Trade]]) -> list[list[Any]]:
        compressed = []
        for arr in trades.values():
            for trade in arr:
                compressed.append(
                    [
                        trade.symbol,
                        trade.price,
                        trade.quantity,
                        trade.buyer,
                        trade.seller,
                        trade.timestamp,
                    ]
                )

        return compressed

    def compress_observations(self, observations: Observation) -> list[Any]:
        conversion_observations = {}
        for product, observation in observations.conversionObservations.items():
            conversion_observations[product] = [
                observation.bidPrice,
                observation.askPrice,
                observation.transportFees,
                observation.exportTariff,
                observation.importTariff,
                observation.sugarPrice,
                observation.sunlightIndex,
            ]

        return [observations.plainValueObservations, conversion_observations]

    def compress_orders(self, orders: dict[Symbol, list[Order]]) -> list[list[Any]]:
        compressed = []
        for arr in orders.values():
            for order in arr:
                compressed.append([order.symbol, order.price, order.quantity])

        return compressed

    def to_json(self, value: Any) -> str:
        return json.dumps(value, cls=ProsperityEncoder, separators=(",", ":"))

    def truncate(self, value: str, max_length: int) -> str:
        lo, hi = 0, min(len(value), max_length)
        out = ""

        while lo <= hi:
            mid = (lo + hi) // 2

            candidate = value[:mid]
            if len(candidate) < len(value):
                candidate += "..."

            encoded_candidate = json.dumps(candidate)

            if len(encoded_candidate) <= max_length:
                out = candidate
                lo = mid + 1
            else:
                hi = mid - 1

        return out


logger = Logger()



GALAXY_SYMBOL = [
    "GALAXY_SOUNDS_DARK_MATTER", "GALAXY_SOUNDS_BLACK_HOLES",
    "GALAXY_SOUNDS_PLANETARY_RINGS", "GALAXY_SOUNDS_SOLAR_WINDS", "GALAXY_SOUNDS_SOLAR_FLAMES",
]
POD_SYMBOL = [
    "SLEEP_POD_SUEDE", "SLEEP_POD_LAMB_WOOL", "SLEEP_POD_POLYESTER",
    "SLEEP_POD_NYLON", "SLEEP_POD_COTTON",
]
MICROCHIP_SYMBOL = [
    "MICROCHIP_CIRCLE", "MICROCHIP_OVAL", "MICROCHIP_SQUARE",
    "MICROCHIP_RECTANGLE", "MICROCHIP_TRIANGLE",
]
PEBBLES_SYMBOL = ["PEBBLES_XS", "PEBBLES_S", "PEBBLES_M", "PEBBLES_L", "PEBBLES_XL"]
ROBOT_SYMBOL = [
    "ROBOT_VACUUMING", "ROBOT_MOPPING", "ROBOT_DISHES", "ROBOT_LAUNDRY", "ROBOT_IRONING",
]
UV_VISOR_SYMBOL = [
    "UV_VISOR_YELLOW", "UV_VISOR_AMBER", "UV_VISOR_ORANGE", "UV_VISOR_RED", "UV_VISOR_MAGENTA",
]
TRANSLATOR_SYMBOL = [
    "TRANSLATOR_SPACE_GRAY", "TRANSLATOR_ASTRO_BLACK", "TRANSLATOR_ECLIPSE_CHARCOAL",
    "TRANSLATOR_GRAPHITE_MIST", "TRANSLATOR_VOID_BLUE",
]
PANEL_SYMBOL = ["PANEL_1X2", "PANEL_2X2", "PANEL_1X4", "PANEL_2X4", "PANEL_4X4"]
OXYGEN_SHAKE_SYMBOL = [
    "OXYGEN_SHAKE_MORNING_BREATH", "OXYGEN_SHAKE_EVENING_BREATH", "OXYGEN_SHAKE_MINT",
    "OXYGEN_SHAKE_CHOCOLATE", "OXYGEN_SHAKE_GARLIC",
]
SNACKPACK_SYMBOL = [
    "SNACKPACK_CHOCOLATE", "SNACKPACK_VANILLA", "SNACKPACK_PISTACHIO",
    "SNACKPACK_STRAWBERRY", "SNACKPACK_RASPBERRY",
]

_ALL_GROUP_SYMBOLS = [
    GALAXY_SYMBOL, POD_SYMBOL, MICROCHIP_SYMBOL, PEBBLES_SYMBOL, ROBOT_SYMBOL,
    UV_VISOR_SYMBOL, TRANSLATOR_SYMBOL, PANEL_SYMBOL, OXYGEN_SHAKE_SYMBOL, SNACKPACK_SYMBOL,
]

POS_LIMITS = {
    **{symbol: 10 for symbol in GALAXY_SYMBOL},
    **{symbol: 10 for symbol in POD_SYMBOL},
    **{symbol: 10 for symbol in MICROCHIP_SYMBOL},
    **{symbol: 10 for symbol in PEBBLES_SYMBOL},
    **{symbol: 10 for symbol in ROBOT_SYMBOL},
    **{symbol: 10 for symbol in UV_VISOR_SYMBOL},
    **{symbol: 10 for symbol in TRANSLATOR_SYMBOL},
    **{symbol: 10 for symbol in PANEL_SYMBOL},
    **{symbol: 10 for symbol in OXYGEN_SHAKE_SYMBOL},
    **{symbol: 10 for symbol in SNACKPACK_SYMBOL},
}

LONG, NEUTRAL, SHORT = 1, 0, -1

ENTRY = 2.5
EXIT = 0.3

DAY = 0              # update each competition day: 0, 1, or 2
DAYS_PER_YEAR = 365
_N = NormalDist()

class ProductTrader:

    def __init__(self, name, state, new_trader_data, product_group=None):

        self.orders = []

        self.name = name
        self.state = state
        #self.prints = prints
        self.new_trader_data = new_trader_data
        self.product_group = name if product_group is None else product_group

        self.last_traderData = self.get_last_traderData()

        self.position_limit = POS_LIMITS.get(self.name, 0)
        self.initial_position = self.state.position.get(self.name, 0) # position at beginning of round

        self.expected_position = self.initial_position # update this if you expect a certain change in position e.g. to already hedge


        self.mkt_buy_orders, self.mkt_sell_orders = self.get_order_depth()
        self.bid_wall, self.wall_mid, self.ask_wall = self.get_walls()
        self.best_bid, self.best_ask = self.get_best_bid_ask()

        self.max_allowed_buy_volume, self.max_allowed_sell_volume = self.get_max_allowed_volume() # gets updated when order created
        self.total_mkt_buy_volume, self.total_mkt_sell_volume = self.get_total_market_buy_sell_volume()

    def get_last_traderData(self):
                        
        last_traderData = {}
        try:
            if self.state.traderData != '':
                last_traderData = json.loads(self.state.traderData)
        except: self.log("ERROR", 'td')

        return last_traderData


    def get_best_bid_ask(self):

        best_bid = best_ask = None

        try:
            if len(self.mkt_buy_orders) > 0:
                best_bid = max(self.mkt_buy_orders.keys())
            if len(self.mkt_sell_orders) > 0:
                best_ask = min(self.mkt_sell_orders.keys())
        except: pass

        return best_bid, best_ask


    def get_walls(self):

        bid_wall = wall_mid = ask_wall = None

        try: bid_wall = min([x for x,_ in self.mkt_buy_orders.items()])
        except: pass
        
        try: ask_wall = max([x for x,_ in self.mkt_sell_orders.items()])
        except: pass

        try: wall_mid = (bid_wall + ask_wall) / 2
        except: pass

        return bid_wall, wall_mid, ask_wall
    
    def get_total_market_buy_sell_volume(self):

        market_bid_volume = market_ask_volume = 0

        try:
            market_bid_volume = sum([v for p, v in self.mkt_buy_orders.items()])
            market_ask_volume = sum([v for p, v in self.mkt_sell_orders.items()])
        except: pass

        return market_bid_volume, market_ask_volume
    

    def get_max_allowed_volume(self):
        max_allowed_buy_volume = self.position_limit - self.initial_position
        max_allowed_sell_volume = self.position_limit + self.initial_position
        return max_allowed_buy_volume, max_allowed_sell_volume

    def get_order_depth(self):

        order_depth, buy_orders, sell_orders = {}, {}, {}

        try: order_depth: OrderDepth = self.state.order_depths[self.name]
        except: pass
        try: buy_orders = {bp: abs(bv) for bp, bv in sorted(order_depth.buy_orders.items(), key=lambda x: x[0], reverse=True)}
        except: pass
        try: sell_orders = {sp: abs(sv) for sp, sv in sorted(order_depth.sell_orders.items(), key=lambda x: x[0])}
        except: pass

        return buy_orders, sell_orders
    

    def bid(self, price, volume, logging=False):
        abs_volume = min(abs(int(volume)), self.max_allowed_buy_volume)
        order = Order(self.name, int(price), abs_volume)
        if logging: self.log("BUYO", {"p":price, "s":self.name, "v":int(volume)}, product_group='ORDERS')
        self.max_allowed_buy_volume -= abs_volume
        self.orders.append(order)

    def ask(self, price, volume, logging=False):
        abs_volume = min(abs(int(volume)), self.max_allowed_sell_volume)
        order = Order(self.name, int(price), -abs_volume)
        if logging: self.log("SELLO", {"p":price, "s":self.name, "v":int(volume)}, product_group='ORDERS')
        self.max_allowed_sell_volume -= abs_volume
        self.orders.append(order)
    
    def log(self, kind, message, product_group=None):
        return
        if product_group is None: product_group = self.product_group

        if product_group == 'ORDERS':
            group = self.prints.get(product_group, [])
            group.append({kind: message})
        else:
            group = self.prints.get(product_group, {})
            group[kind] = message

        self.prints[product_group] = group


    def get_orders(self):
        # overwrite this in each trader
        return {}
    

class GalaxyTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='GALAXY') for s in GALAXY_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data

    def get_orders(self):
        for pebble in self.products:
            pebble.bid(pebble.best_bid+1, pebble.max_allowed_buy_volume)
            pebble.ask(pebble.best_ask-1, pebble.max_allowed_sell_volume)
        
        return {pebble.name: pebble.orders for pebble in self.products}
class PodTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='POD') for s in POD_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data

    def get_orders(self):
        for pebble in self.products:
            pebble.bid(pebble.best_bid+1, pebble.max_allowed_buy_volume)
            pebble.ask(pebble.best_ask-1, pebble.max_allowed_sell_volume)
        
        return {pebble.name: pebble.orders for pebble in self.products}
        return {}

class MicrochipTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='MICROCHIP') for s in MICROCHIP_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data

    def get_orders(self):
        for pebble in self.products:
            pebble.bid(pebble.best_bid+1, pebble.max_allowed_buy_volume)
            pebble.ask(pebble.best_ask-1, pebble.max_allowed_sell_volume)
        
        return {pebble.name: pebble.orders for pebble in self.products}


class PebblesTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='PEBBLES') for s in PEBBLES_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data
    def calculate_ema(self, td_key, value, alpha):
        if td_key not in self.last_traderData:
            self.new_trader_data[td_key] = [value, 0] 
            return value, 0
        old_mean = self.last_traderData[td_key][0]
        new_mean = alpha * value + (1 - alpha) * old_mean
        old_stdev = self.last_traderData[td_key][1]
        new_stdev = (1-alpha)*(old_stdev+alpha*(value-old_mean)**2)
        self.new_trader_data[td_key] = [new_mean, new_stdev]
        return new_mean, new_stdev
    def get_orders(self):
        out = {}
        
        rasberry = self.products[2]
        strawberry = self.products[4]
        mid = 0.5*rasberry.best_bid + 0.5*rasberry.best_ask
        ema , std = self.calculate_ema(rasberry.name, mid, 0.0003)
        skew = 5*(rasberry.initial_position/rasberry.position_limit)
        fairprice = ema-skew
        hasRaspBought = False
        hasRaspSell = False
        for trade in self.state.own_trades.get("PEBBLES_M", []):
            if((trade.buyer == "SUBMISSION" and trade.timestamp == self.state.timestamp-100)):
                hasRaspBought = True
            if((trade.seller == "SUBMISSION" and trade.timestamp == self.state.timestamp-100)):
                hasRaspSell = True
        if  self.state.timestamp >= 7000:
            bid_price = math.floor(fairprice)-13
            ask_price = math.ceil(fairprice)+13
            rasberry.bid(bid_price, min(1, rasberry.max_allowed_buy_volume))
            rasberry.ask(ask_price, min(1, rasberry.max_allowed_sell_volume))
            if(hasRaspBought):
                strawberry.ask(strawberry.best_bid, min(1, strawberry.max_allowed_sell_volume))
            elif(hasRaspSell):
                strawberry.bid(strawberry.best_ask, min(1, strawberry.max_allowed_buy_volume))
        out[strawberry.name] = strawberry.orders
        out[rasberry.name] = rasberry.orders
        
        return out

class RobotTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='ROBOT') for s in ROBOT_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data

    def get_orders(self):
        for pebble in self.products:
            pebble.bid(pebble.best_bid+1, pebble.max_allowed_buy_volume)
            pebble.ask(pebble.best_ask-1, pebble.max_allowed_sell_volume)
        
        return {pebble.name: pebble.orders for pebble in self.products}


class UVVisorTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='UV_VISOR') for s in UV_VISOR_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data

    def get_orders(self):
        out = {}
        for product in self.products:
            if(product.name == "UV_VISOR_AMBER" and self.state.timestamp < 1000):
                product.ask(product.best_bid, product.max_allowed_sell_volume)
                minVal = self.last_traderData.get("AMBER", product.wall_mid)
                if(minVal < product.wall_mid):
                    minVal = product.wall_mid
                self.new_trader_data["AMBER"] = minVal
                if(minVal + 350 < product.wall_mid):
                    product.bid(product.best_ask, product.max_allowed_buy_volume)
            elif product.name != "UV_VISOR_AMBER":
                product.bid(product.best_bid+1, product.max_allowed_buy_volume)
                product.ask(product.best_ask-1, product.max_allowed_sell_volume)
            out[product.name] = product.orders
        return out


class TranslatorTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='UV_VISOR') for s in UV_VISOR_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data

    def get_orders(self):
        for pebble in self.products:
            pebble.bid(pebble.best_bid+1, pebble.max_allowed_buy_volume)
            pebble.ask(pebble.best_ask-1, pebble.max_allowed_sell_volume)
        
        return {pebble.name: pebble.orders for pebble in self.products}


class PanelTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='PANEL') for s in PANEL_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data

    def get_orders(self):
        for pebble in self.products:
            if(pebble.name == "PANEL_1X2"):
                continue
            pebble.bid(pebble.best_bid+1, pebble.max_allowed_buy_volume)
            pebble.ask(pebble.best_ask-1, pebble.max_allowed_sell_volume)
        
        return {pebble.name: pebble.orders for pebble in self.products}


class OxygenShakeTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='OXYGEN_SHAKE') for s in OXYGEN_SHAKE_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data

    def get_orders(self):
        for pebble in self.products:
            pebble.bid(pebble.best_bid+1, pebble.max_allowed_buy_volume)
            pebble.ask(pebble.best_ask-1, pebble.max_allowed_sell_volume)
        
        return {pebble.name: pebble.orders for pebble in self.products}


CHOCOLATE = 'SNACKPACK_CHOCOLATE'
VANILLA = 'SNACKPACK_VANILLA'
STRAWBERRY = 'SNACKPACK_STRAWBERRY'
RASPBERRY = 'SNACKPACK_RASPBERRY'
PISTACHIO = 'SNACKPACK_PISTACHIO'

strb_rspb_mean_reversion_thr = 120
strb_rspb_mean_reversion_window = 1400
choc_vanilla_mean_reversion_thr = 100
choc_vanilla_mean_reversion_window = 1700

strb_rspb_z_thr = 2.4
choc_vanilla_z_thr = 2.6

class SnackPackTrader:
    def __init__(self, state, new_trader_data):
        self.products = {s: ProductTrader(s, state, new_trader_data, product_group='SNACKPACK') for s in SNACKPACK_SYMBOL}
        self.state = state
        self.last_traderData = self.products[CHOCOLATE].last_traderData
        self.new_trader_data = new_trader_data

        self.indicators = self.calculate_indicators()

    def calculate_ema(self, td_key, window, value):
        old_mean = self.last_traderData.get(td_key, 0)
        alpha = 2/(window+1)
        new_mean = alpha * value + (1 - alpha) * old_mean
        self.new_trader_data[td_key] = new_mean

        return new_mean
    
    def calculate_sma(self, td_key, window, value):
        history = self.last_traderData.get(td_key, [])#[value] * window)
        history = (history + [value])[-window:]
        self.new_trader_data[td_key] = history

        sma = sum(history) / len(history)
        std = np.std(history) if len(history) > 1 else None

        return sma, std



    def calculate_indicators(self):

        indicators = {
            'ema_c_v_dev': None, #chocolate - vanilla
            'ema_s_r_dev': None, #strawberry - raspberry
            'sma_c_v_z': None, #chocolate - vanilla
            'sma_s_r_z': None, #strawberry - raspberry

            # 'mean_theo_diffs': {},
            # 'current_theo_diffs': {},
            # 'switch_means': {},
        }


        if self.products[CHOCOLATE].wall_mid is not None and self.products[VANILLA].wall_mid is not None:

            choc_vanilla_diff = self.products[CHOCOLATE].wall_mid - self.products[VANILLA].wall_mid
            # new_mean_price = self.calculate_ema('ema_c_v', choc_vanilla_mean_reversion_window, choc_vanilla_diff)
            # indicators['ema_c_v_dev'] = choc_vanilla_diff - new_mean_price

            new_mean_price, std = self.calculate_sma('sma_c_v', choc_vanilla_mean_reversion_window, choc_vanilla_diff)
            if std:
                indicators['sma_c_v_z'] = (choc_vanilla_diff - new_mean_price) / std

            strb_rspb_diff = self.products[STRAWBERRY].wall_mid - self.products[RASPBERRY].wall_mid
            # new_mean_price = self.calculate_ema('ema_s_r', strb_rspb_mean_reversion_window, strb_rspb_diff)
            # indicators['ema_s_r_dev'] = strb_rspb_diff - new_mean_price

            new_mean_price, std = self.calculate_sma('sma_s_r', strb_rspb_mean_reversion_window, strb_rspb_diff)
            if std:
                indicators['sma_s_r_z'] = (strb_rspb_diff - new_mean_price) / std

        return indicators
    
    
    def get_choc_vanilla_orders(self):

        out = {}
        choc = self.products[CHOCOLATE]
        vanilla = self.products[VANILLA]

        if self.indicators.get('sma_c_v_z') is not None:

            current_deviation = self.indicators['sma_c_v_z']

            #iv_deviation = self.indicators['current_theo_diffs'][product.name] - self.indicators['mean_theo_diffs'][product.name]
            #current_deviation += iv_deviation
 
            if current_deviation > choc_vanilla_z_thr and choc.max_allowed_sell_volume > 0 and vanilla.max_allowed_buy_volume > 0:
                choc.ask(choc.best_bid, choc.max_allowed_sell_volume)
                vanilla.bid(vanilla.best_ask, vanilla.max_allowed_buy_volume)

            elif current_deviation < -choc_vanilla_z_thr and vanilla.max_allowed_sell_volume > 0 and choc.max_allowed_buy_volume > 0:
                vanilla.ask(vanilla.best_bid, vanilla.max_allowed_sell_volume)
                choc.bid(choc.best_ask, choc.max_allowed_buy_volume)

        out[choc.name] = choc.orders
        out[vanilla.name] = vanilla.orders

        return out
    
    def get_strb_rspb_orders(self):

        out = {}
        strb = self.products[STRAWBERRY]
        rspb = self.products[RASPBERRY]

        if self.indicators.get('sma_s_r_z') is not None:

            current_deviation = self.indicators['sma_s_r_z']

            #iv_deviation = self.indicators['current_theo_diffs'][product.name] - self.indicators['mean_theo_diffs'][product.name]
            #current_deviation += iv_deviation
 
            if current_deviation > strb_rspb_z_thr and strb.max_allowed_sell_volume > 0 and rspb.max_allowed_buy_volume > 0:
                strb.ask(strb.best_bid, 1)#strb.max_allowed_sell_volume)
                rspb.bid(rspb.best_ask, 1)#rspb.max_allowed_buy_volume)

            elif current_deviation < -strb_rspb_z_thr and rspb.max_allowed_sell_volume > 0 and strb.max_allowed_buy_volume > 0:
                rspb.ask(rspb.best_bid, 1)#rspb.max_allowed_sell_volume)
                strb.bid(strb.best_ask, 1)#strb.max_allowed_buy_volume)

        out[strb.name] = strb.orders
        out[rspb.name] = rspb.orders

        return out
    
    def get_pist_orders(self):
        out = {}
        pist = self.products[PISTACHIO]
        if pist.best_bid is not None:
            pist.ask(pist.best_bid, pist.max_allowed_sell_volume)

        out[pist.name] = pist.orders
        return out
        

    def get_orders(self):

        orders = {
            **self.get_choc_vanilla_orders(), # order important, first product, then hedge
            **self.get_strb_rspb_orders(),
            **self.get_pist_orders()
        }

        return orders

class Trader:

    def bid(self):
        return 15
    

    def run(self, state: TradingState):
        result: dict[str, list[Order]] = {}
        new_trader_data = {}
        conversions = 0

        group_traders = [
            (GALAXY_SYMBOL,        GalaxyTrader),
            (POD_SYMBOL,           PodTrader),
            (MICROCHIP_SYMBOL,     MicrochipTrader),
            (PEBBLES_SYMBOL,       PebblesTrader),
            (ROBOT_SYMBOL,         RobotTrader),
            (UV_VISOR_SYMBOL,      UVVisorTrader),
            (TRANSLATOR_SYMBOL,    TranslatorTrader),
            (PANEL_SYMBOL,         PanelTrader),
            (OXYGEN_SHAKE_SYMBOL,  OxygenShakeTrader),
            (SNACKPACK_SYMBOL,     SnackPackTrader),
        ]
        for symbols, trader_class in group_traders:
            if any(s in state.order_depths for s in symbols):
                trader = trader_class(state, new_trader_data)
                result.update(trader.get_orders())

        try: final_trader_data = json.dumps(new_trader_data)
        except: final_trader_data = ''
        logger.flush(state, result, conversions, final_trader_data)
        return result, conversions, final_trader_data
