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
        return {}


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
        return {}


class PebblesTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='PEBBLES') for s in PEBBLES_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data

    def get_orders(self):
                    # total = 0
            # #calculate fair price
            # for productTrader in self.products:
            #     #if productTrader.name == pebble.name: continue
            #     total += productTrader.wall_mid

            # offset = 0
            # # if total > 50000:
            # #     offset = -1
            # # elif total < 50000:
            # #     offset = 1
        for pebble in self.products:
            pebble.bid(pebble.best_bid+1, pebble.max_allowed_buy_volume)
            pebble.ask(pebble.best_ask-1, pebble.max_allowed_sell_volume)
        
        return {pebble.name: pebble.orders for pebble in self.products}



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
        return {}


class UVVisorTrader:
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
        return {}



##### TRANSLATOR

translator_z_thr = 2.5
translator_mr_window = 1500

blue_gray_z_thr = 2.5
blue_gray_mr_window = 1000

BLUE = 'TRANSLATOR_VOID_BLUE'
GRAY = 'TRANSLATOR_SPACE_GRAY'

class TranslatorTrader:
    def __init__(self, state, new_trader_data):
        self.products = {s: ProductTrader(s, state, new_trader_data, product_group='TRANSLATOR') for s in TRANSLATOR_SYMBOL}
        self.state = state
        self.last_traderData = self.products[BLUE].last_traderData
        self.new_trader_data = new_trader_data

        self.indicators = self.calculate_indicators()
    
    def calculate_sma(self, td_key, window, value):
        history = self.last_traderData.get(td_key, [])#[value] * window)
        history = (history + [value])[-window:]
        self.new_trader_data[td_key] = history

        sma = sum(history) / len(history)
        std = np.std(history) if len(history) > 1 else None

        return sma, std


    def calculate_indicators(self):

        indicators = {
            'sma_tot_z': None,
            'sma_b_g_z': None
        }

        if (product.wall_mid is not None for product in self.products):

            avg = 0
            for product in self.products:
                avg += product.wall_mid
            avg /= 5

            new_mean_price, std = self.calculate_sma('sma_tot', translator_mr_window, avg)
            if std:
                indicators['sma_tot_z'] = (avg - new_mean_price) / std

        if self.products[BLUE].wall_mid is not None and self.products[GRAY].wall_mid is not None:

            blue_gray_diff = self.products[BLUE].wall_mid - self.products[GRAY].wall_mid
            # new_mean_price = self.calculate_ema('ema_c_v', choc_vanilla_mean_reversion_window, choc_vanilla_diff)
            # indicators['ema_c_v_dev'] = choc_vanilla_diff - new_mean_price

            new_mean_price, std = self.calculate_sma('sma_b_g', choc_vanilla_mean_reversion_window, blue_gray_diff)
            if std:
                indicators['sma_b_g_z'] = (blue_gray_diff - new_mean_price) / std

        return indicators
    
    
    def get_all_orders(self):

        out = {}


        if self.indicators.get('sma_tot_z') is not None:

            current_deviation = self.indicators['sma_tot_z']

            if current_deviation > translator_z_thr:
                for product in self.products:
                    product.ask(product.best_bid, product.max_allowed_sell_volume)
                    

            elif current_deviation < -translator_z_thr:
                for product in self.products:
                    product.bid(product.best_ask, product.max_allowed_buy_volume)

        for product in self.products:
            out[product.name] = product.orders

        return out
    
    def get_blue_gray_orders(self):

        out = {}
        blue = self.products[BLUE]
        gray = self.products[GRAY]

        if self.indicators.get('sma_b_g_z') is not None:

            current_deviation = self.indicators['sma_b_g_z']

            #iv_deviation = self.indicators['current_theo_diffs'][product.name] - self.indicators['mean_theo_diffs'][product.name]
            #current_deviation += iv_deviation
 
            if current_deviation > blue_gray_z_thr and blue.max_allowed_sell_volume > 0 and gray.max_allowed_buy_volume > 0:
                blue.ask(blue.best_bid, blue.max_allowed_sell_volume)
                gray.bid(gray.best_ask, gray.max_allowed_buy_volume)

            elif current_deviation < -choc_vanilla_z_thr and gray.max_allowed_sell_volume > 0 and blue.max_allowed_buy_volume > 0:
                gray.ask(gray.best_bid, gray.max_allowed_sell_volume)
                blue.bid(blue.best_ask, blue.max_allowed_buy_volume)

        out[blue.name] = blue.orders
        out[gray.name] = gray.orders

        return out
    
    def get_orders(self):

        orders = {
            **self.get_b_g_orders(), # order important, first product, then hedge
        }

        return orders


class PanelTrader:
    def __init__(self, state, new_trader_data):
        self.products = [ProductTrader(s, state, new_trader_data, product_group='PANEL') for s in PANEL_SYMBOL]
        self.state = state
        self.last_traderData = self.products[0].last_traderData
        self.new_trader_data = new_trader_data

    def get_orders(self):
        for pebble in self.products:
            pebble.bid(pebble.best_bid+1, pebble.max_allowed_buy_volume)
            pebble.ask(pebble.best_ask-1, pebble.max_allowed_sell_volume)
        
        return {pebble.name: pebble.orders for pebble in self.products}
        return {}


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
        return {}

####### SNACKPACK ####### SNACKPACK ####### SNACKPACK ####### SNACKPACK ####### SNACKPACK ####### SNACKPACK 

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
    

"""
CLAUDE TEST
"""

# from typing import Dict, List
# from collections import deque
# # Rolling window for spread z-score (longer than EMA span — needs to be much
# # slower than the deviation half-life of ~80 ticks)
# CHOC_VAN_WINDOW    = 2000
# CHOC_VAN_Z_SKIP    = 0.5
 
# STRAW_RASP_WINDOW  = 2000
# STRAW_RASP_Z_SKIP  = 0.75
 
# POS_LIMIT          = 10
# MIN_OBS_FOR_Z      = 200    # don't trust z until we have at least this many obs
 
 
# # ============================================================================
# # Helper class for tracking a rolling spread
# # ============================================================================
 
# class RollingSpread:
#     """Maintains rolling mean and std of a spread series. O(1) per update."""
 
#     __slots__ = ('window', 'history', '_sum', '_sum2')
 
#     def __init__(self, window: int):
#         self.window = window
#         self.history: deque = deque(maxlen=window)
#         self._sum  = 0.0
#         self._sum2 = 0.0
 
#     def update(self, value: float) -> None:
#         if len(self.history) == self.window:
#             old = self.history[0]
#             self._sum  -= old
#             self._sum2 -= old * old
#         self.history.append(value)
#         self._sum  += value
#         self._sum2 += value * value
 
#     def zscore(self, value: float) -> float:
#         n = len(self.history)
#         if n < MIN_OBS_FOR_Z:
#             return 0.0
#         mean = self._sum / n
#         var  = max(self._sum2 / n - mean * mean, 1e-9)
#         std  = var ** 0.5
#         return (value - mean) / std
 
#     def state(self) -> dict:
#         return {
#             'h': list(self.history),
#             's':  self._sum,
#             's2': self._sum2,
#         }
 
#     @classmethod
#     def from_state(cls, window: int, state: dict) -> 'RollingSpread':
#         obj = cls(window)
#         if not state:
#             return obj
#         for v in state.get('h', []):
#             obj.history.append(v)
#         obj._sum  = state.get('s',  sum(obj.history))
#         obj._sum2 = state.get('s2', sum(v*v for v in obj.history))
#         return obj
    
# class SnackPackTrader:
#     """
#     Pair market-maker for SNACKPACK products.
    
#     Trades two pairs:
#       1. CHOC ↔ VAN  (correlation -0.916, sum drifts ~80-tick half-life)
#       2. STRAW ↔ RASP  (correlation -0.92, similar dynamics)
 
#     Replaces the user's prior EMA-deviation aggressive-crossing approach.
#     """
 
#     def __init__(self, state, new_trader_data):
#         # The user's pattern: pull a ProductTrader for each symbol.
#         # We assume the same `ProductTrader` class is available in the user's codebase
#         # and provides .best_bid, .best_ask, .max_allowed_buy_volume, .max_allowed_sell_volume,
#         # .bid(price, qty), .ask(price, qty)
#         self.products = {s: ProductTrader(s, state, new_trader_data, product_group='SNACKPACK')  # type: ignore  # noqa: F821
#                          for s in SNACKPACK_SYMBOL}
#         self.state = state
#         self.last_traderData = self.products[CHOCOLATE].last_traderData
#         self.new_trader_data = new_trader_data
 
#         # Restore rolling spread state
#         cv_state = self.last_traderData.get('cv_spread', {})
#         sr_state = self.last_traderData.get('sr_spread', {})
#         self.cv_spread = RollingSpread.from_state(CHOC_VAN_WINDOW, cv_state)
#         self.sr_spread = RollingSpread.from_state(STRAW_RASP_WINDOW, sr_state)
 
#         # Compute current spreads & z-scores once
#         self._compute_signals()
 
#         # Persist updated rolling state
#         self.new_trader_data['cv_spread'] = self.cv_spread.state()
#         self.new_trader_data['sr_spread'] = self.sr_spread.state()
 
#     # ---------------------------------------------------------------- signals
#     def _compute_signals(self):
#         choc = self.products[CHOCOLATE]
#         van  = self.products[VANILLA]
#         straw= self.products[STRAWBERRY]
#         rasp = self.products[RASPBERRY]
 
#         # CHOC-VAN spread
#         if choc.wall_mid is not None and van.wall_mid is not None:
#             cv = choc.wall_mid - van.wall_mid
#             self.cv_spread.update(cv)
#             self.cv_z = self.cv_spread.zscore(cv)
#         else:
#             self.cv_z = 0.0
 
#         # STRAW-RASP spread
#         if straw.wall_mid is not None and rasp.wall_mid is not None:
#             sr = straw.wall_mid - rasp.wall_mid
#             self.sr_spread.update(sr)
#             self.sr_z = self.sr_spread.zscore(sr)
#         else:
#             self.sr_z = 0.0
 
#     # ---------------------------------------------------------- choc / vanilla
#     def get_choc_vanilla_orders(self) -> Dict[str, list]:
#         out = {}
#         choc = self.products[CHOCOLATE]
#         van  = self.products[VANILLA]
#         z = self.cv_z
 
#         if choc.best_bid is not None and choc.best_ask is not None \
#                 and van.best_bid is not None and van.best_ask is not None:
 
#             # Z > +z_skip: CHOC is rich vs VAN
#             #   -> stop buying CHOC, stop selling VAN
#             # Z < -z_skip: CHOC is cheap vs VAN
#             #   -> stop selling CHOC, stop buying VAN
#             zs = CHOC_VAN_Z_SKIP
 
#             do_buy_choc  = z < +zs
#             do_sell_choc = z > -zs
#             do_buy_van   = z > -zs
#             do_sell_van  = z < +zs
 
#             # Quote AT touch (passive market-make)
#             if do_buy_choc and choc.max_allowed_buy_volume > 0:
#                 choc.bid(choc.best_bid, choc.max_allowed_buy_volume)
#             if do_sell_choc and choc.max_allowed_sell_volume > 0:
#                 choc.ask(choc.best_ask, choc.max_allowed_sell_volume)
#             if do_buy_van and van.max_allowed_buy_volume > 0:
#                 van.bid(van.best_bid, van.max_allowed_buy_volume)
#             if do_sell_van and van.max_allowed_sell_volume > 0:
#                 van.ask(van.best_ask, van.max_allowed_sell_volume)
 
#         out[choc.name] = choc.orders
#         out[van.name]  = van.orders
#         return out
 
#     # ----------------------------------------------------- strawberry / rasp
#     def get_strb_rspb_orders(self) -> Dict[str, list]:
#         out = {}
#         straw = self.products[STRAWBERRY]
#         rasp  = self.products[RASPBERRY]
#         z = self.sr_z
 
#         if straw.best_bid is not None and straw.best_ask is not None \
#                 and rasp.best_bid is not None and rasp.best_ask is not None:
 
#             zs = STRAW_RASP_Z_SKIP
#             do_buy_s  = z < +zs
#             do_sell_s = z > -zs
#             do_buy_r  = z > -zs
#             do_sell_r = z < +zs
 
#             if do_buy_s and straw.max_allowed_buy_volume > 0:
#                 straw.bid(straw.best_bid, straw.max_allowed_buy_volume)
#             if do_sell_s and straw.max_allowed_sell_volume > 0:
#                 straw.ask(straw.best_ask, straw.max_allowed_sell_volume)
#             if do_buy_r and rasp.max_allowed_buy_volume > 0:
#                 rasp.bid(rasp.best_bid, rasp.max_allowed_buy_volume)
#             if do_sell_r and rasp.max_allowed_sell_volume > 0:
#                 rasp.ask(rasp.best_ask, rasp.max_allowed_sell_volume)
 
#         out[straw.name] = straw.orders
#         out[rasp.name]  = rasp.orders
#         return out
    
#     def get_orders(self):

#         orders = {
#             **self.get_choc_vanilla_orders(), # order important, first product, then hedge
#             **self.get_strb_rspb_orders()
#         }

#         return orders




class Trader:

    def bid(self):
        return 15
    

    def run(self, state: TradingState):
        result: dict[str, list[Order]] = {}
        new_trader_data = {}
        conversions = 0

        group_traders = [
            #(GALAXY_SYMBOL,        GalaxyTrader),
            #(POD_SYMBOL,           PodTrader),
            #(MICROCHIP_SYMBOL,     MicrochipTrader),
            #(PEBBLES_SYMBOL,       PebblesTrader),
            #(ROBOT_SYMBOL,         RobotTrader),
            #(UV_VISOR_SYMBOL,      UVVisorTrader),
            (TRANSLATOR_SYMBOL,    TranslatorTrader),
            #(PANEL_SYMBOL,         PanelTrader),
            #(OXYGEN_SHAKE_SYMBOL,  OxygenShakeTrader),
            #(SNACKPACK_SYMBOL,     SnackPackTrader),
        ]
        for symbols, trader_class in group_traders:
            if any(s in state.order_depths for s in symbols):
                trader = trader_class(state, new_trader_data)
                result.update(trader.get_orders())

        try: final_trader_data = json.dumps(new_trader_data)
        except: final_trader_data = ''
        logger.flush(state, result, conversions, final_trader_data)
        return result, conversions, final_trader_data