# ========================================================================
# CODE FACTORY V14.4 — Snabb Template-baserad Kodgenerering (1ms)
# ========================================================================
# UPGRADE: 2026-01-23 (Session 14)
#   ✔ CAS Integration — Emits FACTORY_OUTPUT signals
#
# PREVIOUS: V14.3
#   ✔ Template syntax - använder __PARAM__ istället för {param}
#   ✔ Detta undviker konflikt med JSX {} syntax
# ========================================================================

import re

# CAS Integration
try:
    from core.cas import emit_factory_output, Chain
    CAS_AVAILABLE = True
except ImportError:
    CAS_AVAILABLE = False
    print("[CODE FACTORY] Warning: CAS module not found, signals disabled")
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum

class ComponentType(Enum):
    WIDGET = "widget"
    DASHBOARD = "dashboard"
    API = "api"
    FORM = "form"
    CHART = "chart"
    TABLE = "table"
    MODAL = "modal"
    CARD = "card"
    DOCUMENT = "document"  # Compliance documents


@dataclass
class FactoryResult:
    """Resultat från Code Factory"""
    code: str
    component_type: ComponentType
    framework: str
    props: List[str]
    template_used: str
    generation_time_ms: float


class CodeFactory:
    """
    Code Factory — Snabb template-baserad kodgenerering.
    
    Genererar komponenter på ~1ms genom att matcha mot templates.
    Används i Trinity Bridge DETERMINISTIC mode.
    """
    
    VERSION = "1.0.0"
    
    def __init__(self):
        self.templates = self._load_templates()
        print(f"[CODE FACTORY] Initialized v{self.VERSION} with {len(self.templates)} templates")
    
    def _load_templates(self) -> Dict:
        """Ladda alla templates - använder __PARAM__ syntax"""
        return {
            # ============================================================
            # CHAKRA UI WIDGETS
            # ============================================================
            "chakra_gauge_widget": {
                "type": ComponentType.WIDGET,
                "framework": "chakra",
                "triggers": ["gauge", "progress", "meter", "soc", "battery", "level"],
                "template": '''import { Box, CircularProgress, CircularProgressLabel, Text, VStack, Icon } from '@chakra-ui/react';
import { __ICON__ } from 'react-icons/fa';

interface __NAME__Props {
  value: number;
  max?: number;
  label?: string;
  unit?: string;
}

export const __NAME__: React.FC<__NAME__Props> = ({ 
  value, 
  max = 100, 
  label = "__LABEL__",
  unit = "__UNIT__"
}) => {
  const percentage = Math.min((value / max) * 100, 100);
  
  const getColor = () => {
    if (percentage > 50) return 'green.400';
    if (percentage > 20) return 'yellow.400';
    return 'red.400';
  };

  return (
    <VStack spacing={2} p={4} bg="gray.800" borderRadius="lg">
      <Text fontSize="sm" color="gray.400">{label}</Text>
      <CircularProgress 
        value={percentage} 
        size="80px" 
        color={getColor()}
        trackColor="gray.600"
      >
        <CircularProgressLabel color="white">
          {value}{unit}
        </CircularProgressLabel>
      </CircularProgress>
    </VStack>
  );
};

export default __NAME__;
''',
                "params": ["name", "label", "unit", "icon"]
            },
            
            "chakra_stat_card": {
                "type": ComponentType.CARD,
                "framework": "chakra",
                "triggers": ["stat", "card", "metric", "kpi", "value", "summary"],
                "template": '''import { Box, Stat, StatLabel, StatNumber, StatHelpText, StatArrow, Icon } from '@chakra-ui/react';
import { __ICON__ } from 'react-icons/fa';

interface __NAME__Props {
  label: string;
  value: number | string;
  change?: number;
  unit?: string;
}

export const __NAME__: React.FC<__NAME__Props> = ({ 
  label, 
  value, 
  change,
  unit = "__UNIT__"
}) => {
  return (
    <Box p={4} bg="gray.800" borderRadius="lg" minW="200px">
      <Stat>
        <StatLabel color="gray.400" display="flex" alignItems="center" gap={2}>
          <Icon as={__ICON__} />
          {label}
        </StatLabel>
        <StatNumber color="white">{value}{unit}</StatNumber>
        {change !== undefined && (
          <StatHelpText>
            <StatArrow type={change >= 0 ? 'increase' : 'decrease'} />
            {Math.abs(change)}%
          </StatHelpText>
        )}
      </Stat>
    </Box>
  );
};

export default __NAME__;
''',
                "params": ["name", "unit", "icon"]
            },
            
            "chakra_button": {
                "type": ComponentType.WIDGET,
                "framework": "chakra",
                "triggers": ["button", "btn", "action", "click"],
                "template": '''import { Button, Icon, Spinner } from '@chakra-ui/react';
import { __ICON__ } from 'react-icons/fa';

interface __NAME__Props {
  label?: string;
  onClick?: () => void;
  isLoading?: boolean;
  variant?: 'solid' | 'outline' | 'ghost';
  colorScheme?: string;
}

export const __NAME__: React.FC<__NAME__Props> = ({ 
  label = "__LABEL__",
  onClick,
  isLoading = false,
  variant = "solid",
  colorScheme = "blue"
}) => {
  return (
    <Button
      leftIcon={!isLoading ? <Icon as={__ICON__} /> : undefined}
      onClick={onClick}
      isLoading={isLoading}
      variant={variant}
      colorScheme={colorScheme}
    >
      {label}
    </Button>
  );
};

export default __NAME__;
''',
                "params": ["name", "label", "icon"]
            },
            
            # ============================================================
            # CHAKRA UI DASHBOARD
            # ============================================================
            "chakra_dashboard": {
                "type": ComponentType.DASHBOARD,
                "framework": "chakra",
                "triggers": ["dashboard", "overview", "panel", "monitor", "layout"],
                "template": '''import { Box, Grid, GridItem, Heading, VStack } from '@chakra-ui/react';

interface __NAME__Props {
  title?: string;
  children?: React.ReactNode;
}

export const __NAME__: React.FC<__NAME__Props> = ({ 
  title = "__TITLE__",
  children 
}) => {
  return (
    <Box p={6} bg="gray.900" minH="100vh">
      <VStack spacing={6} align="stretch">
        <Heading size="lg" color="white">{title}</Heading>
        
        <Grid 
          templateColumns="repeat(auto-fit, minmax(250px, 1fr))" 
          gap={6}
        >
          {children}
        </Grid>
      </VStack>
    </Box>
  );
};

export default __NAME__;
''',
                "params": ["name", "title"]
            },
            
            # ============================================================
            # CHAKRA UI CHARTS
            # ============================================================
            "chakra_line_chart": {
                "type": ComponentType.CHART,
                "framework": "chakra",
                "triggers": ["chart", "line", "graph", "trend", "history", "timeseries", "solar", "production"],
                "template": '''import { Box, Text } from '@chakra-ui/react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

interface DataPoint {
  name: string;
  value: number;
}

interface __NAME__Props {
  data?: DataPoint[];
  title?: string;
  color?: string;
  yAxisLabel?: string;
}

// Mock data för demo
const mockData: DataPoint[] = Array.from({ length: 24 }, (_, i) => ({
  name: `${i}:00`,
  value: Math.max(0, Math.sin((i - 6) * Math.PI / 12) * 10 + Math.random() * 2)
}));

export const __NAME__: React.FC<__NAME__Props> = ({ 
  data = mockData,
  title = "__TITLE__",
  color = "#3182CE",
  yAxisLabel = "kW"
}) => {
  return (
    <Box p={4} bg="gray.800" borderRadius="lg">
      <Text fontSize="sm" color="gray.400" mb={4}>{title}</Text>
      <ResponsiveContainer width="100%" height={250}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#4A5568" />
          <XAxis dataKey="name" stroke="#A0AEC0" fontSize={12} />
          <YAxis stroke="#A0AEC0" fontSize={12} label={{ value: yAxisLabel, angle: -90, position: 'insideLeft', fill: '#A0AEC0' }} />
          <Tooltip 
            contentStyle={{ backgroundColor: '#2D3748', border: 'none', borderRadius: '8px' }}
            labelStyle={{ color: '#E2E8F0' }}
          />
          <Line 
            type="monotone" 
            dataKey="value" 
            stroke={color} 
            strokeWidth={2}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </Box>
  );
};

export default __NAME__;
''',
                "params": ["name", "title"]
            },
            
            # ============================================================
            # SPOT PRICE / ELECTRICITY PRICE PANEL
            # ============================================================
            "tailwind_spot_price": {
                "type": ComponentType.WIDGET,
                "framework": "tailwind",
                "triggers": ["spot", "price", "electricity", "el", "elpris", "spotpris", "hourly", "kwh price"],
                "template": '''import React, { useState, useEffect } from 'react';
import { TrendingUp, TrendingDown, Minus, Zap, Clock, Calendar } from 'lucide-react';

interface SpotPrice {
  price: number;
  currency: string;
  region: string;
  trend: 'up' | 'down' | 'stable';
  change: number;
  changePercent: number;
}

interface HourlyPrice {
  hour: string;
  price: number;
  isCurrentHour: boolean;
}

const __NAME__: React.FC<{ className?: string }> = ({ className = '' }) => {
  const [currentPrice, setCurrentPrice] = useState<SpotPrice>({
    price: 0.085,
    currency: 'EUR',
    region: 'SE3',
    trend: 'down',
    change: -0.012,
    changePercent: -12.37
  });

  const [hourlyPrices] = useState<HourlyPrice[]>(
    Array.from({ length: 24 }, (_, i) => ({
      hour: String(i).padStart(2, '0'),
      price: 0.05 + Math.sin(i / 4) * 0.08 + Math.random() * 0.02,
      isCurrentHour: i === new Date().getHours()
    }))
  );

  const [lastUpdate, setLastUpdate] = useState(new Date());

  useEffect(() => {
    const interval = setInterval(() => {
      const variation = (Math.random() - 0.5) * 0.02;
      const newPrice = Math.max(0.001, currentPrice.price + variation);
      const change = newPrice - 0.097;
      setCurrentPrice(prev => ({
        ...prev,
        price: newPrice,
        change,
        changePercent: (change / 0.097) * 100,
        trend: change > 0 ? 'up' : change < 0 ? 'down' : 'stable'
      }));
      setLastUpdate(new Date());
    }, 5000);
    return () => clearInterval(interval);
  }, [currentPrice.price]);

  const getTrendIcon = () => {
    if (currentPrice.trend === 'up') return <TrendingUp className="h-5 w-5 text-red-400" />;
    if (currentPrice.trend === 'down') return <TrendingDown className="h-5 w-5 text-green-400" />;
    return <Minus className="h-5 w-5 text-gray-400" />;
  };

  const maxPrice = Math.max(...hourlyPrices.map(h => h.price));
  const minPrice = Math.min(...hourlyPrices.map(h => h.price));

  return (
    <div className={`bg-gray-900 rounded-lg border border-gray-700 ${className}`}>
      <div className="p-6 border-b border-gray-700 flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 bg-yellow-500 rounded-lg flex items-center justify-center">
            <Zap className="h-6 w-6 text-gray-900" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-white">Spot Price</h2>
            <p className="text-sm text-gray-400">Region {currentPrice.region}</p>
          </div>
        </div>
        <div className="flex items-center space-x-2 text-gray-400">
          <Clock className="h-4 w-4" />
          <span className="text-sm">{lastUpdate.toLocaleTimeString()}</span>
        </div>
      </div>

      <div className="p-6 bg-gray-800 text-center border-b border-gray-700">
        <div className="text-3xl font-bold text-white mb-2">
          {currentPrice.price.toFixed(3)} {currentPrice.currency}/kWh
        </div>
        <div className={`flex items-center justify-center space-x-2 ${
          currentPrice.trend === 'up' ? 'text-red-400' : 'text-green-400'
        }`}>
          {getTrendIcon()}
          <span>{currentPrice.change >= 0 ? '+' : ''}{currentPrice.change.toFixed(3)}</span>
          <span className="text-sm">({currentPrice.changePercent.toFixed(1)}%)</span>
        </div>
      </div>

      <div className="p-6">
        <div className="flex justify-between mb-4">
          <h3 className="text-lg font-semibold text-white flex items-center space-x-2">
            <Calendar className="h-5 w-5" />
            <span>Today's Prices</span>
          </h3>
          <div className="text-sm">
            <span className="text-green-400">Min: {minPrice.toFixed(3)}</span>
            <span className="mx-2 text-gray-400">|</span>
            <span className="text-red-400">Max: {maxPrice.toFixed(3)}</span>
          </div>
        </div>
        <div className="space-y-2 max-h-64 overflow-y-auto">
          {hourlyPrices.map(h => (
            <div key={h.hour} className={`flex items-center space-x-3 p-2 rounded-lg ${
              h.isCurrentHour ? 'bg-yellow-500/20 border border-yellow-500/30' : 'bg-gray-800'
            }`}>
              <span className="w-8 text-sm text-gray-300">{h.hour}</span>
              <div className="flex-1 bg-gray-700 rounded-full h-6 relative">
                <div className={`h-full rounded-full ${
                  h.price > 0.15 ? 'bg-red-500' : h.price > 0.10 ? 'bg-yellow-500' : 'bg-green-500'
                }`} style={{ width: `${(h.price / maxPrice) * 100}%` }} />
                <span className="absolute right-2 top-1 text-xs text-white">{h.price.toFixed(3)}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default __NAME__;
''',
                "params": ["name"]
            },

            # ============================================================
            # DOCK / OUTLET GRID
            # ============================================================
            "chakra_outlet_grid": {
                "type": ComponentType.WIDGET,
                "framework": "chakra",
                "triggers": ["outlet", "grid", "shelly", "dock", "pier", "brygga", "post", "stolpe"],
                "template": '''import { Box, Text, SimpleGrid, HStack, Badge, VStack, Icon } from '@chakra-ui/react';
import { FaPlug } from 'react-icons/fa';

interface Outlet {
  id: string;
  power: number;
  isActive: boolean;
}

interface __NAME__Props {
  name?: string;
  outlets?: Outlet[];
  postsCount?: number;
  outletsPerPost?: number;
}

// Mock data
const generateMockOutlets = (count: number): Outlet[] => 
  Array.from({ length: count }, (_, i) => ({
    id: `outlet-${i + 1}`,
    power: Math.random() * 3000,
    isActive: Math.random() > 0.3
  }));

export const __NAME__: React.FC<__NAME__Props> = ({ 
  name = "__LABEL__",
  outlets,
  postsCount = 5,
  outletsPerPost = 4
}) => {
  const totalOutlets = postsCount * outletsPerPost;
  const outletData = outlets || generateMockOutlets(totalOutlets);
  const activeCount = outletData.filter(o => o.isActive).length;
  const totalPower = outletData.reduce((sum, o) => sum + (o.isActive ? o.power : 0), 0);

  return (
    <Box p={4} bg="gray.800" borderRadius="lg">
      <HStack justify="space-between" mb={4}>
        <HStack>
          <Icon as={FaPlug} color="blue.400" />
          <Text fontWeight="semibold" color="white">{name}</Text>
        </HStack>
        <Badge colorScheme="blue">{activeCount}/{totalOutlets} Active</Badge>
      </HStack>
      
      <VStack spacing={3} align="stretch">
        <HStack justify="space-between">
          <Text fontSize="sm" color="gray.400">Total Power:</Text>
          <Text fontWeight="semibold" color="white">{(totalPower / 1000).toFixed(1)} kW</Text>
        </HStack>
        
        <SimpleGrid columns={outletsPerPost} spacing={1}>
          {outletData.map((outlet) => (
            <Box
              key={outlet.id}
              w={6}
              h={6}
              borderRadius="sm"
              bg={outlet.isActive ? 'blue.400' : 'gray.600'}
              title={`${outlet.id}: ${outlet.isActive ? `${outlet.power.toFixed(0)}W` : 'Inactive'}`}
              cursor="pointer"
              _hover={{ opacity: 0.8 }}
            />
          ))}
        </SimpleGrid>
      </VStack>
    </Box>
  );
};

export default __NAME__;
''',
                "params": ["name", "label"]
            },
            
            # ============================================================
            # CHARGING STATION / GUEST DOCK
            # ============================================================
            "chakra_charging_station": {
                "type": ComponentType.CARD,
                "framework": "chakra",
                "triggers": ["charging", "station", "ev", "laddning", "guest", "gäst", "laddstolpe"],
                "template": '''import { Box, Text, VStack, HStack, Badge, Icon } from '@chakra-ui/react';
import { FaChargingStation } from 'react-icons/fa';

interface ChargingPost {
  id: string;
  power: number;
  status: 'available' | 'charging' | 'offline';
}

interface __NAME__Props {
  name?: string;
  posts?: ChargingPost[];
}

const mockPosts: ChargingPost[] = [
  { id: 'post-1', power: 7200, status: 'charging' },
  { id: 'post-2', power: 0, status: 'available' },
  { id: 'post-3', power: 11000, status: 'charging' },
];

export const __NAME__: React.FC<__NAME__Props> = ({ 
  name = "__LABEL__",
  posts = mockPosts
}) => {
  const totalPower = posts.reduce((sum, p) => sum + p.power, 0);
  const chargingCount = posts.filter(p => p.status === 'charging').length;

  return (
    <Box p={4} bg="gray.800" borderRadius="lg">
      <HStack justify="space-between" mb={4}>
        <HStack>
          <Icon as={FaChargingStation} color="blue.400" />
          <Text fontWeight="semibold" color="white">{name}</Text>
        </HStack>
        <Badge colorScheme="green">{chargingCount} Charging</Badge>
      </HStack>
      
      <VStack spacing={3} align="stretch">
        <HStack justify="space-between">
          <Text fontSize="sm" color="gray.400">Total Power:</Text>
          <Text fontWeight="semibold" color="white">{(totalPower / 1000).toFixed(1)} kW</Text>
        </HStack>
        
        {posts.map((post, i) => (
          <HStack key={post.id} justify="space-between">
            <HStack>
              <Box
                w={3}
                h={3}
                borderRadius="full"
                bg={
                  post.status === 'charging' ? 'green.400' :
                  post.status === 'available' ? 'gray.400' : 'red.400'
                }
              />
              <Text fontSize="sm" color="gray.300">Post {i + 1}</Text>
            </HStack>
            <Text fontSize="sm" fontWeight="semibold" color="white">
              {post.power > 0 ? `${(post.power / 1000).toFixed(1)} kW` : '—'}
            </Text>
          </HStack>
        ))}
      </VStack>
    </Box>
  );
};

export default __NAME__;
''',
                "params": ["name", "label"]
            },
            
            # ============================================================
            # ENERGY FLOW / SANKEY
            # ============================================================
            "chakra_energy_flow": {
                "type": ComponentType.CHART,
                "framework": "chakra",
                "triggers": ["energy", "flow", "sankey", "flöde", "distribution"],
                "template": '''import { Box, Text, VStack, HStack, Icon, Divider, SimpleGrid } from '@chakra-ui/react';
import { FaSolarPanel, FaBolt, FaPlug } from 'react-icons/fa';

interface FlowData {
  solar: number;
  battery: number;
  consumption: number;
  grid: number;
}

interface __NAME__Props {
  data?: FlowData;
  title?: string;
}

const mockData: FlowData = {
  solar: 8.5,
  battery: 78,
  consumption: 12.1,
  grid: 1.4
};

export const __NAME__: React.FC<__NAME__Props> = ({ 
  data = mockData,
  title = "__TITLE__"
}) => {
  const batteryCharging = data.solar > data.consumption;

  return (
    <Box p={4} bg="gray.800" borderRadius="lg">
      <Text fontSize="sm" color="gray.400" mb={4}>{title}</Text>
      
      <SimpleGrid columns={3} spacing={4} mb={4}>
        <VStack>
          <Icon as={FaSolarPanel} boxSize={8} color="yellow.400" />
          <Text fontSize="xs" color="gray.400">Solar</Text>
          <Text fontSize="lg" fontWeight="bold" color="yellow.400">{data.solar} kW</Text>
        </VStack>
        <VStack>
          <Icon as={FaBolt} boxSize={8} color="blue.400" />
          <Text fontSize="xs" color="gray.400">Battery</Text>
          <Text fontSize="lg" fontWeight="bold" color="blue.400">
            {batteryCharging ? '+' : ''}{(data.solar - data.consumption + data.grid).toFixed(1)} kW
          </Text>
          <Text fontSize="xs" color="gray.500">{data.battery}%</Text>
        </VStack>
        <VStack>
          <Icon as={FaPlug} boxSize={8} color="green.400" />
          <Text fontSize="xs" color="gray.400">Load</Text>
          <Text fontSize="lg" fontWeight="bold" color="green.400">{data.consumption} kW</Text>
        </VStack>
      </SimpleGrid>
      
      <Divider borderColor="gray.600" my={3} />
      
      <VStack spacing={2} fontSize="sm" align="stretch">
        <HStack justify="space-between">
          <Text color="gray.400">Grid Import:</Text>
          <Text color="white">{data.grid} kW</Text>
        </HStack>
        <HStack justify="space-between">
          <Text color="gray.400">Self Consumption:</Text>
          <Text color="white">{((1 - data.grid / data.consumption) * 100).toFixed(0)}%</Text>
        </HStack>
      </VStack>
    </Box>
  );
};

export default __NAME__;
''',
                "params": ["name", "title"]
            },
            
            # ============================================================
            # API TEMPLATES
            # ============================================================
            "api_crud": {
                "type": ComponentType.API,
                "framework": "express",
                "triggers": ["api", "crud", "endpoint", "rest", "backend"],
                "template": '''import express from 'express';
import { z } from 'zod';

const router = express.Router();

// Schema validation
const __NAME__Schema = z.object({
  id: z.string().optional(),
  // Add your fields here
  createdAt: z.date().optional(),
  updatedAt: z.date().optional(),
});

type __NAME__ = z.infer<typeof __NAME__Schema>;

// In-memory store (replace with database)
let items: __NAME__[] = [];

// GET all
router.get('/', (req, res) => {
  res.json(items);
});

// GET by ID
router.get('/:id', (req, res) => {
  const item = items.find(i => i.id === req.params.id);
  if (!item) return res.status(404).json({ error: 'Not found' });
  res.json(item);
});

// POST create
router.post('/', (req, res) => {
  try {
    const data = __NAME__Schema.parse(req.body);
    const item = { ...data, id: Date.now().toString(), createdAt: new Date() };
    items.push(item);
    res.status(201).json(item);
  } catch (e) {
    res.status(400).json({ error: 'Invalid data' });
  }
});

// PUT update
router.put('/:id', (req, res) => {
  const index = items.findIndex(i => i.id === req.params.id);
  if (index === -1) return res.status(404).json({ error: 'Not found' });
  
  try {
    const data = __NAME__Schema.parse(req.body);
    items[index] = { ...items[index], ...data, updatedAt: new Date() };
    res.json(items[index]);
  } catch (e) {
    res.status(400).json({ error: 'Invalid data' });
  }
});

// DELETE
router.delete('/:id', (req, res) => {
  const index = items.findIndex(i => i.id === req.params.id);
  if (index === -1) return res.status(404).json({ error: 'Not found' });
  
  items.splice(index, 1);
  res.status(204).send();
});

export default router;
''',
                "params": ["name"]
            },
            
            # ============================================================
            # FORM TEMPLATES
            # ============================================================
            # ============================================================
            # COMPLIANCE DOCUMENT TEMPLATES
            # ============================================================
            "gdpr_privacy_policy": {
                "type": ComponentType.DOCUMENT,
                "framework": "markdown",
                "triggers": ["gdpr", "privacy", "policy", "dataskydd", "integritet", "personuppgift"],
                "template": '''# Privacy Policy

_Last updated: __DATE___

**Organization:** __COMPANY__

---

## 1. Introduction

This Privacy Policy describes how __COMPANY__ ("we", "us", or "our") collects, uses, and protects personal data in accordance with the General Data Protection Regulation (GDPR) and applicable data protection laws.

---

## 2. Data Controller

**Company:** __COMPANY__  
**Address:** __ADDRESS__  
**Email:** __EMAIL__  
**Data Protection Officer:** __DPO__

---

## 3. Personal Data We Collect

We collect the following categories of personal data:

| Category | Examples | Legal Basis |
|----------|----------|-------------|
| **Identity Data** | Name, email, phone | Contract performance |
| **Technical Data** | IP address, browser type | Legitimate interest |
| **Usage Data** | Service interaction logs | Legitimate interest |
| **Payment Data** | Billing information | Contract performance |

---

## 4. How We Use Your Data

We process personal data for the following purposes:

- **Service Delivery** - To provide and maintain our services
- **Communication** - To respond to inquiries and support requests
- **Legal Compliance** - To comply with applicable laws and regulations
- **Security** - To protect against unauthorized access and fraud

---

## 5. Legal Basis for Processing (GDPR Article 6)

| Purpose | Legal Basis |
|---------|-------------|
| Service delivery | Contract performance (Art. 6(1)(b)) |
| Marketing | Consent (Art. 6(1)(a)) |
| Security | Legitimate interest (Art. 6(1)(f)) |
| Legal compliance | Legal obligation (Art. 6(1)(c)) |

---

## 6. Data Retention

We retain personal data only as long as necessary:

- **Account data:** Duration of service + __RETENTION__ years
- **Transaction records:** __RETENTION__ years (legal requirement)
- **Marketing preferences:** Until consent withdrawn

---

## 7. Your Rights (GDPR Articles 15-22)

You have the following rights regarding your personal data:

- **Access** (Art. 15) - Request a copy of your data
- **Rectification** (Art. 16) - Correct inaccurate data
- **Erasure** (Art. 17) - Request deletion ("right to be forgotten")
- **Restriction** (Art. 18) - Limit processing
- **Portability** (Art. 20) - Receive data in machine-readable format
- **Objection** (Art. 21) - Object to processing

To exercise these rights, contact: __EMAIL__

---

## 8. Data Transfers

__TRANSFER_SECTION__

---

## 9. Security Measures

We implement appropriate technical and organizational measures:

- Encryption of data in transit (TLS 1.3)
- Encryption of data at rest (AES-256)
- Access controls and authentication
- Regular security assessments
- Employee training on data protection

---

## 10. Data Breach Notification

In accordance with GDPR Article 33, we will notify the supervisory authority within 72 hours of becoming aware of a personal data breach that poses a risk to individuals\' rights and freedoms.

---

## 11. Contact Information

For questions about this policy or data protection:

**Email:** __EMAIL__  
**Data Protection Officer:** __DPO__

---

## 12. Changes to This Policy

We may update this policy periodically. Material changes will be communicated via email or service notification.

---

*This policy complies with GDPR requirements. Document generated by ComplieDocs.*
''',
                "params": ["company", "email", "dpo", "address", "date", "retention"]
            },
            
            "gdpr_data_processing_agreement": {
                "type": ComponentType.DOCUMENT,
                "framework": "markdown",
                "triggers": ["dpa", "data processing", "processor", "controller", "biträdesavtal", "article 28"],
                "template": '''# Data Processing Agreement

_Effective Date: __DATE___

---

## Parties

**Data Controller:** __CONTROLLER__  
**Data Processor:** __PROCESSOR__

This Data Processing Agreement ("DPA") is entered into pursuant to GDPR Article 28.

---

## 1. Subject Matter and Duration

### 1.1 Subject Matter
The Processor shall process personal data on behalf of the Controller as described in Annex 1.

### 1.2 Duration
This DPA shall remain in effect for the duration of the Main Agreement.

---

## 2. Nature and Purpose of Processing

| Attribute | Description |
|-----------|-------------|
| **Purpose** | __PURPOSE__ |
| **Nature** | __NATURE__ |
| **Data Categories** | __DATA_CATEGORIES__ |
| **Data Subjects** | __DATA_SUBJECTS__ |

---

## 3. Processor Obligations (Article 28(3))

The Processor shall:

- [ ] Process data only on documented instructions from Controller
- [ ] Ensure persons processing data are bound by confidentiality
- [ ] Implement appropriate security measures (Article 32)
- [ ] Not engage sub-processors without prior authorization
- [ ] Assist Controller with data subject requests
- [ ] Assist Controller with DPIA and prior consultation
- [ ] Delete or return all personal data upon termination
- [ ] Make available all information to demonstrate compliance
- [ ] Allow and contribute to audits

---

## 4. Security Measures (Article 32)

The Processor implements the following measures:

**Technical Measures:**
- Encryption at rest and in transit
- Access control systems
- Logging and monitoring
- Regular security testing

**Organizational Measures:**
- Security policies and procedures
- Employee training
- Incident response procedures
- Vendor management

---

## 5. Sub-processors

### 5.1 Authorization
The Controller grants __SUBPROCESSOR_AUTH__ for engaging sub-processors.

### 5.2 Current Sub-processors
__SUBPROCESSOR_LIST__

---

## 6. Data Subject Rights

The Processor shall assist the Controller in responding to requests from data subjects exercising their rights under GDPR Articles 15-22.

---

## 7. Data Breach Notification

The Processor shall notify the Controller without undue delay (within __BREACH_HOURS__ hours) after becoming aware of a personal data breach.

---

## 8. Termination

Upon termination, the Processor shall:
- [ ] Return all personal data to Controller, OR
- [ ] Delete all personal data and certify deletion

Timeline: Within __TERMINATION_DAYS__ days of termination.

---

## 9. Signatures

**Data Controller:**

Name: ____________________  
Title: ____________________  
Date: ____________________  
Signature: ____________________

**Data Processor:**

Name: ____________________  
Title: ____________________  
Date: ____________________  
Signature: ____________________

---

*This DPA complies with GDPR Article 28 requirements.*
''',
                "params": ["controller", "processor", "date", "purpose"]
            },
            
            "nis2_incident_response": {
                "type": ComponentType.DOCUMENT,
                "framework": "markdown",
                "triggers": ["nis2", "incident", "response", "cybersecurity", "cyber", "breach", "incidenthantering"],
                "template": '''# Incident Response Plan

_Version: 1.0_  
_Last Updated: __DATE___

**Organization:** __COMPANY__

---

## 1. Purpose

This Incident Response Plan establishes procedures for detecting, responding to, and recovering from cybersecurity incidents in accordance with NIS2 Directive Article 21.

---

## 2. Scope

This plan applies to:
- All information systems and networks
- All employees, contractors, and third parties
- All locations where company systems are accessed

---

## 3. Incident Classification

| Severity | Description | Response Time | Notification |
|----------|-------------|---------------|---------------|
| **Critical** | System-wide breach, data exfiltration | Immediate | Within 24 hours |
| **High** | Significant service disruption | < 1 hour | Within 72 hours |
| **Medium** | Limited impact, contained | < 4 hours | Internal only |
| **Low** | Minor issues, no data impact | < 24 hours | Logged only |

---

## 4. Incident Response Team

| Role | Responsibility | Contact |
|------|----------------|----------|
| **Incident Commander** | Overall coordination | __COMMANDER__ |
| **Technical Lead** | Technical investigation | __TECH_LEAD__ |
| **Communications Lead** | Internal/external comms | __COMMS_LEAD__ |
| **Legal/Compliance** | Regulatory notification | __LEGAL__ |

---

## 5. Response Phases

### Phase 1: Detection & Identification
- [ ] Monitor security alerts and logs
- [ ] Verify incident authenticity
- [ ] Classify severity level
- [ ] Activate incident response team

### Phase 2: Containment
- [ ] Isolate affected systems
- [ ] Preserve evidence
- [ ] Prevent further damage
- [ ] Document all actions

### Phase 3: Eradication
- [ ] Identify root cause
- [ ] Remove threat actors/malware
- [ ] Patch vulnerabilities
- [ ] Verify clean state

### Phase 4: Recovery
- [ ] Restore systems from clean backups
- [ ] Verify system integrity
- [ ] Monitor for reinfection
- [ ] Return to normal operations

### Phase 5: Post-Incident
- [ ] Conduct lessons learned session
- [ ] Update procedures as needed
- [ ] Document incident report
- [ ] Implement improvements

---

## 6. Notification Requirements (NIS2 Article 23)

### 6.1 Regulatory Notification
| Timeframe | Requirement |
|-----------|-------------|
| 24 hours | Early warning to CSIRT/authority |
| 72 hours | Incident notification |
| 1 month | Final report |

### 6.2 Notification Contacts
- **National CSIRT:** __CSIRT_CONTACT__
- **Supervisory Authority:** __AUTHORITY__

---

## 7. Communication Templates

### Internal Notification
```
SUBJECT: [SEVERITY] Security Incident - [Brief Description]

An incident has been detected affecting [systems/data].
Severity: [Level]
Status: [Investigating/Contained/Resolved]
Actions Required: [Specific actions]
```

### External Notification (if required)
```
To: [Regulatory Authority]
Re: NIS2 Incident Notification

We are reporting a cybersecurity incident as required under NIS2.
[Details per Article 23 requirements]
```

---

## 8. Documentation Requirements

All incidents must be documented with:
- [ ] Timeline of events
- [ ] Systems affected
- [ ] Data potentially compromised
- [ ] Response actions taken
- [ ] Root cause analysis
- [ ] Recommendations

---

## 9. Testing and Training

| Activity | Frequency |
|----------|----------|
| Tabletop exercises | Quarterly |
| Technical drills | Semi-annually |
| Full simulation | Annually |
| Plan review | Annually |

---

## 10. Document Control

| Version | Date | Author | Changes |
|---------|------|--------|----------|
| 1.0 | __DATE__ | __AUTHOR__ | Initial version |

---

*This plan complies with NIS2 Directive Article 21 requirements.*
''',
                "params": ["company", "date", "commander", "author"]
            },
            
            "nis2_access_control": {
                "type": ComponentType.DOCUMENT,
                "framework": "markdown",
                "triggers": ["access control", "access policy", "åtkomstkontroll", "behörighet", "authorization"],
                "template": '''# Access Control Policy

_Last updated: __DATE___

**Organization:** __COMPANY__

---

## 1. Purpose

This policy defines the principles and requirements for controlling access to information systems, applications, and data within __COMPANY__ in accordance with NIS2 Article 21(i) and ISO 27001 Annex A.9.

---

## 2. Scope

This policy applies to:
- All employees, contractors, and temporary personnel
- All internal systems and applications
- Cloud-based services and third-party platforms
- Administrative, privileged, and user-level access

---

## 3. Access Control Principles

| Principle | Description |
|-----------|-------------|
| **Least Privilege** | Users receive minimum access necessary |
| **Need-to-Know** | Access based on job requirements |
| **Separation of Duties** | Critical functions divided among roles |
| **Defense in Depth** | Multiple layers of access control |

---

## 4. Access Control Model

__COMPANY__ implements: **__ACCESS_MODEL__**

| Attribute | Configuration |
|-----------|---------------|
| Access Model | __ACCESS_MODEL__ |
| MFA Required | __MFA_SCOPE__ |
| Review Frequency | __REVIEW_FREQ__ |

---

## 5. User Access Management

### 5.1 Access Request Process
1. User submits access request via __REQUEST_SYSTEM__
2. Manager approval required
3. Security review for privileged access
4. Access provisioned within __SLA__ hours
5. User notified and trained

### 5.2 Access Revocation
| Trigger | Timeline |
|---------|----------|
| Termination | Immediate |
| Role change | Within 24 hours |
| Leave of absence | Same day |
| Security incident | Immediate |

---

## 6. Authentication Requirements

| Requirement | Standard |
|-------------|----------|
| Password minimum length | __PWD_LENGTH__ characters |
| Password complexity | Upper, lower, number, special |
| Password expiration | __PWD_EXPIRY__ days |
| Failed login lockout | After __LOCKOUT__ attempts |
| Session timeout | __TIMEOUT__ minutes |

---

## 7. Multi-Factor Authentication

MFA is required for:
- [ ] All remote access
- [ ] Privileged accounts
- [ ] Access to sensitive data
- [ ] Cloud service administration

---

## 8. Privileged Access Management

### 8.1 Privileged Account Types
- System administrators
- Database administrators
- Security administrators
- Service accounts

### 8.2 Controls
- [ ] Separate privileged credentials
- [ ] Just-in-time access where possible
- [ ] Session recording for audit
- [ ] Regular privileged access reviews

---

## 9. Access Reviews

| Review Type | Frequency | Responsible |
|-------------|-----------|-------------|
| User access | __REVIEW_FREQ__ | Managers |
| Privileged access | Monthly | Security |
| Service accounts | Quarterly | IT Operations |
| Third-party access | Quarterly | Vendor Management |

---

## 10. Compliance

| Regulation | Article | Requirement |
|------------|---------|-------------|
| NIS2 | Art. 21(i) | Access control policies |
| NIS2 | Art. 21(j) | Multi-factor authentication |
| ISO 27001 | A.9.2 | User access management |
| ISO 27001 | A.9.4 | System access control |

---

*This policy complies with NIS2 and ISO 27001 requirements.*
''',
                "params": ["company", "date", "access_model", "mfa_scope"]
            },
            
            "soc2_security_policy": {
                "type": ComponentType.DOCUMENT,
                "framework": "markdown",
                "triggers": ["soc2", "soc 2", "security policy", "säkerhetspolicy", "trust services"],
                "template": '''# Information Security Policy

_Version: 1.0_  
_Effective Date: __DATE___

**Organization:** __COMPANY__

---

## 1. Purpose

This policy establishes the information security framework for __COMPANY__ to protect the confidentiality, integrity, and availability of information assets in accordance with SOC 2 Trust Services Criteria.

---

## 2. Scope

This policy applies to:
- All information assets owned or managed by __COMPANY__
- All employees, contractors, and third parties
- All systems processing customer data

---

## 3. Security Principles (SOC 2 Trust Services)

| Principle | Description |
|-----------|-------------|
| **Security** | Protection against unauthorized access |
| **Availability** | System availability for operation |
| **Processing Integrity** | Complete, accurate processing |
| **Confidentiality** | Protection of confidential information |
| **Privacy** | Personal information handling |

---

## 4. Roles and Responsibilities

| Role | Responsibility |
|------|----------------|
| **Executive Management** | Policy approval, resource allocation |
| **Security Team** | Policy implementation, monitoring |
| **IT Operations** | Technical controls, maintenance |
| **All Employees** | Policy compliance, incident reporting |

---

## 5. Risk Management

### 5.1 Risk Assessment
- Annual comprehensive risk assessment
- Quarterly vulnerability assessments
- Continuous threat monitoring

### 5.2 Risk Treatment
| Option | When Used |
|--------|----------|
| Mitigate | Cost-effective controls available |
| Transfer | Insurance or contracts |
| Accept | Low risk, documented approval |
| Avoid | Eliminate risk source |

---

## 6. Access Control

See Access Control Policy for detailed requirements.

| Control | Requirement |
|---------|-------------|
| Authentication | MFA for all users |
| Authorization | Role-based access |
| Review | Quarterly access reviews |

---

## 7. Data Protection

### 7.1 Data Classification
| Level | Description | Controls |
|-------|-------------|----------|
| Public | Publicly available | Basic |
| Internal | Business use only | Access control |
| Confidential | Sensitive business data | Encryption + access |
| Restricted | Highly sensitive | Full controls |

### 7.2 Encryption Standards
- Data at rest: AES-256
- Data in transit: TLS 1.3
- Key management: __KEY_MGMT__

---

## 8. Incident Management

See Incident Response Plan for detailed procedures.

| Severity | Response Time | Escalation |
|----------|---------------|------------|
| Critical | Immediate | Executive |
| High | < 1 hour | Security Lead |
| Medium | < 4 hours | IT Manager |
| Low | < 24 hours | Service Desk |

---

## 9. Business Continuity

| Metric | Target |
|--------|--------|
| RTO | __RTO__ hours |
| RPO | __RPO__ hours |
| Backup frequency | __BACKUP_FREQ__ |

---

## 10. Compliance and Audit

### 10.1 Internal Audits
- Quarterly security assessments
- Annual policy review
- Continuous monitoring

### 10.2 External Audits
- Annual SOC 2 Type II audit
- Penetration testing: __PENTEST_FREQ__

---

## 11. Training and Awareness

| Training | Frequency | Audience |
|----------|-----------|----------|
| Security awareness | Annual | All staff |
| Phishing simulation | Quarterly | All staff |
| Technical security | As needed | IT/Dev |
| Policy updates | When changed | Affected staff |

---

## 12. Policy Review

This policy is reviewed annually or when significant changes occur.

| Version | Date | Author | Changes |
|---------|------|--------|----------|
| 1.0 | __DATE__ | __AUTHOR__ | Initial version |

---

*This policy supports SOC 2 Type II compliance.*
''',
                "params": ["company", "date", "author", "rto", "rpo"]
            },
            
            "chakra_form": {
                "type": ComponentType.FORM,
                "framework": "chakra",
                "triggers": ["form", "input", "submit", "entry"],
                "template": '''import { 
  Box, 
  Button, 
  FormControl, 
  FormLabel, 
  Input, 
  VStack,
  useToast 
} from '@chakra-ui/react';
import { useState } from 'react';

interface __NAME__Data {
  name: string;
  email: string;
}

interface __NAME__Props {
  onSubmit?: (data: __NAME__Data) => void;
}

export const __NAME__: React.FC<__NAME__Props> = ({ onSubmit }) => {
  const [formData, setFormData] = useState<__NAME__Data>({
    name: '',
    email: '',
  });
  const [isLoading, setIsLoading] = useState(false);
  const toast = useToast();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    
    try {
      await onSubmit?.(formData);
      toast({
        title: 'Success',
        status: 'success',
        duration: 3000,
      });
    } catch (error) {
      toast({
        title: 'Error',
        status: 'error',
        duration: 3000,
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Box as="form" onSubmit={handleSubmit} p={4} bg="gray.800" borderRadius="lg">
      <VStack spacing={4}>
        <FormControl isRequired>
          <FormLabel color="gray.400">Name</FormLabel>
          <Input
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            bg="gray.700"
            border="none"
            color="white"
          />
        </FormControl>
        
        <FormControl isRequired>
          <FormLabel color="gray.400">Email</FormLabel>
          <Input
            type="email"
            value={formData.email}
            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            bg="gray.700"
            border="none"
            color="white"
          />
        </FormControl>
        
        <Button
          type="submit"
          colorScheme="blue"
          isLoading={isLoading}
          width="full"
        >
          Submit
        </Button>
      </VStack>
    </Box>
  );
};

export default __NAME__;
''',
                "params": ["name"]
            },
            
            # ============================================================
            # TABLE TEMPLATES
            # ============================================================
            "chakra_table": {
                "type": ComponentType.TABLE,
                "framework": "chakra",
                "triggers": ["table", "list", "data", "rows"],
                "template": '''import { 
  Table, 
  Thead, 
  Tbody, 
  Tr, 
  Th, 
  Td, 
  Box,
  Text 
} from '@chakra-ui/react';

interface __NAME__Item {
  id: string;
  [key: string]: any;
}

interface Column {
  key: string;
  label: string;
}

interface __NAME__Props {
  data: __NAME__Item[];
  columns: Column[];
  title?: string;
}

export const __NAME__: React.FC<__NAME__Props> = ({ 
  data, 
  columns,
  title = "__TITLE__"
}) => {
  return (
    <Box p={4} bg="gray.800" borderRadius="lg" overflowX="auto">
      <Text fontSize="sm" color="gray.400" mb={4}>{title}</Text>
      <Table variant="simple" size="sm">
        <Thead>
          <Tr>
            {columns.map(col => (
              <Th key={col.key} color="gray.400" borderColor="gray.600">
                {col.label}
              </Th>
            ))}
          </Tr>
        </Thead>
        <Tbody>
          {data.map(item => (
            <Tr key={item.id}>
              {columns.map(col => (
                <Td key={col.key} color="white" borderColor="gray.700">
                  {item[col.key]}
                </Td>
              ))}
            </Tr>
          ))}
        </Tbody>
      </Table>
    </Box>
  );
};

export default __NAME__;
''',
                "params": ["name", "title"]
            },
        }
    
    def build(self, task: str, framework: str = "chakra") -> FactoryResult:
        """
        Bygg komponent från task description.
        """
        import time
        start = time.time()
        
        task_lower = task.lower()
        
        # Hitta bästa matchande template
        best_match = None
        best_score = 0
        
        for name, template in self.templates.items():
            # Kolla framework-match
            if framework and template["framework"] != framework:
                if not any(t in task_lower for t in template["triggers"]):
                    continue
            
            # Räkna trigger-matchningar
            score = sum(1 for t in template["triggers"] if t in task_lower)
            
            if score > best_score:
                best_score = score
                best_match = name
        
        if not best_match:
            best_match = "chakra_stat_card"
        
        template = self.templates[best_match]
        
        # Extrahera parametrar från task
        params = self._extract_params(task, template["params"])
        
        # Generera kod från template - ersätt __PARAM__ med värden
        code = template["template"]
        code = code.replace("__NAME__", params.get("name", "Component"))
        code = code.replace("__LABEL__", params.get("label", "Label"))
        code = code.replace("__UNIT__", params.get("unit", ""))
        code = code.replace("__ICON__", params.get("icon", "FaInfoCircle"))
        code = code.replace("__TITLE__", params.get("title", "Title"))
        
        elapsed = (time.time() - start) * 1000
        
        # Emit CAS signal for traceability
        if CAS_AVAILABLE:
            emit_factory_output(
                emitter="code_factory_v14",
                factory_type="code",
                template_id=best_match,
                output_type=template["type"].value,
                details={
                    "framework": template["framework"],
                    "params": params,
                    "generation_time_ms": round(elapsed, 2),
                    "code_length": len(code)
                }
            )
        
        return FactoryResult(
            code=code,
            component_type=template["type"],
            framework=template["framework"],
            props=template["params"],
            template_used=best_match,
            generation_time_ms=elapsed
        )
    
    def _extract_params(self, task: str, param_names: List[str]) -> Dict[str, str]:
        """Extrahera parametervärden från task description"""
        params = {}
        
        # Name - försök extrahera från task
        name_match = re.search(r'(\w+Widget|\w+Card|\w+Chart|\w+Form|\w+Table|\w+Dashboard|\w+Grid|\w+Station|\w+Flow|\w+Gauge)', task, re.IGNORECASE)
        if name_match:
            params["name"] = name_match.group(1)
        else:
            words = re.findall(r'\b[A-Za-z]+\b', task)
            important = [w for w in words if w.lower() not in ['a', 'an', 'the', 'with', 'for', 'and', 'or', 'in', 'on', 'to', 'of']]
            if important:
                params["name"] = "".join(w.capitalize() for w in important[:2])
            else:
                params["name"] = "CustomWidget"
        
        # Label - from name
        params["label"] = re.sub(r'(Widget|Card|Chart|Grid|Station|Flow|Gauge)$', '', params["name"])
        if not params["label"]:
            params["label"] = params["name"]
        
        # Unit
        unit_patterns = [
            (r'procent|%|percent', '%'),
            (r'kwh|kilowatt.hour', 'kWh'),
            (r'\bkw\b|kilowatt', 'kW'),
            (r'watt|\bW\b', 'W'),
            (r'volt|\bV\b', 'V'),
            (r'ampere|amp|\bA\b', 'A'),
            (r'celsius|°C', '°C'),
        ]
        params["unit"] = ""
        for pattern, unit in unit_patterns:
            if re.search(pattern, task.lower()):
                params["unit"] = unit
                break
        
        # Icon
        icon_map = {
            'battery': 'FaBatteryFull',
            'energy': 'FaBolt',
            'power': 'FaBolt',
            'solar': 'FaSun',
            'sun': 'FaSun',
            'temperature': 'FaThermometerHalf',
            'wind': 'FaWind',
            'water': 'FaTint',
            'chart': 'FaChartLine',
            'user': 'FaUser',
            'settings': 'FaCog',
            'home': 'FaHome',
            'car': 'FaCar',
            'electric': 'FaPlug',
            'plug': 'FaPlug',
            'outlet': 'FaPlug',
            'dock': 'FaAnchor',
            'marina': 'FaAnchor',
            'charging': 'FaChargingStation',
            'flow': 'FaStream',
        }
        params["icon"] = "FaInfoCircle"
        for keyword, icon in icon_map.items():
            if keyword in task.lower():
                params["icon"] = icon
                break
        
        # Title
        params["title"] = params.get("label", "Dashboard")
        
        return params
    
    def list_templates(self) -> List[Dict]:
        """Lista alla tillgängliga templates"""
        return [
            {
                "name": name,
                "type": t["type"].value,
                "framework": t["framework"],
                "triggers": t["triggers"]
            }
            for name, t in self.templates.items()
        ]


# ========================================================================
# TEST
# ========================================================================
if __name__ == "__main__":
    factory = CodeFactory()
    
    print("\n🧪 Testing Code Factory v1.0.3...")
    
    result = factory.build("battery gauge widget", "chakra")
    print(f"\n✅ Generated: {result.template_used}")
    print(f"   First 200 chars:\n{result.code[:200]}")
