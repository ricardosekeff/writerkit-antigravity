/**
 * Definição dos 10 personagens do Visual WriterKit.
 * Proporção 50/50 (5 homens e 5 mulheres) alinhada às folhas
 * personagens_escritorio.jpeg (office) e personagens_herois.jpeg (heroes),
 * com sorteio aleatório de nomes brasileiros respeitando o gênero a cada carregamento.
 */

const MALE_NAMES = [
  'Heitor', 'Carlos', 'Rafael', 'Gabriel', 'Tiago',
  'Lucas', 'Mateus', 'Bruno', 'Daniel', 'Felipe',
  'Gustavo', 'Henrique', 'Eduardo', 'André', 'Leonardo',
  'Rodrigo', 'Vinícius', 'Caio', 'Diego', 'Murilo',
];

const FEMALE_NAMES = [
  'Mariana', 'Larissa', 'Beatriz', 'Camila', 'Helena',
  'Fernanda', 'Juliana', 'Amanda', 'Carolina', 'Patrícia',
  'Renata', 'Letícia', 'Natália', 'Isabela', 'Clara',
  'Aline', 'Bianca', 'Luiza', 'Sofia', 'Gabriela',
];

function shuffle(list) {
  const arr = [...list];
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

const BASE_AGENT_DEFS = [
  {
    id: 'boss',
    gender: 'M',
    roleTitle: 'Chefe',
    heroTitle: 'Armadura de Ferro',
    role: 'Diretor Executivo',
    shortRole: 'Chefe',
    isBoss: true,
    deskTile: { x: 6, y: 2 },
    deskFurnitureTile: { x: 6, y: 3 },
    waveTile: { x: 6, y: 4 },
    visitTile: { x: 8, y: 4 },
    palette: {
      skin: '#f4c7a0',
      skinShade: '#d99f76',
      hair: '#c8ccd0',
      shirt: '#253147',
      shirtShade: '#171f2e',
      pants: '#1d222e',
      accent: '#f4c542',
      accessory: 'crown',
    },
  },
  {
    id: 'setup',
    gender: 'M',
    roleTitle: 'Setup',
    heroTitle: 'Arqueiro da Mira',
    role: 'Diretor de Produção',
    shortRole: 'Setup',
    deskTile: { x: 4, y: 8 },
    deskFurnitureTile: { x: 4, y: 9 },
    visitTile: { x: 5, y: 10 },
    palette: {
      skin: '#f2c49b',
      skinShade: '#d49a6f',
      hair: '#5c3d28',
      shirt: '#2e6fa8',
      shirtShade: '#1d4c75',
      pants: '#2b3240',
      accent: '#f6d55c',
      accessory: 'cap',
    },
  },
  {
    id: 'planning',
    gender: 'F',
    roleTitle: 'Planejamento',
    heroTitle: 'Espiã da Noite',
    role: 'Diretora Editorial',
    shortRole: 'Plano',
    deskTile: { x: 13, y: 8 },
    deskFurnitureTile: { x: 13, y: 9 },
    visitTile: { x: 14, y: 10 },
    palette: {
      skin: '#e8b38b',
      skinShade: '#c78c62',
      hair: '#594235',
      shirt: '#8c6d46',
      shirtShade: '#634c30',
      pants: '#2c2c34',
      accent: '#e9d8a6',
      accessory: 'glasses',
    },
  },
  {
    id: 'drafting',
    gender: 'M',
    roleTitle: 'Redação',
    heroTitle: 'Guerreiro do Trovão',
    role: 'Diretor de Aquisições',
    shortRole: 'Redação',
    deskTile: { x: 22, y: 8 },
    deskFurnitureTile: { x: 22, y: 9 },
    visitTile: { x: 23, y: 10 },
    palette: {
      skin: '#f7cfb0',
      skinShade: '#dba582',
      hair: '#5c3c24',
      shirt: '#8f6538',
      shirtShade: '#634525',
      pants: '#3a2d24',
      accent: '#fff1d0',
      accessory: 'beret',
    },
  },
  {
    id: 'code',
    gender: 'F',
    roleTitle: 'Código',
    heroTitle: 'Agente Tecnológica',
    role: 'Diretora Digital',
    shortRole: 'Código',
    deskTile: { x: 4, y: 12 },
    deskFurnitureTile: { x: 4, y: 13 },
    visitTile: { x: 5, y: 14 },
    palette: {
      skin: '#f0c09a',
      skinShade: '#cf976d',
      hair: '#5c3d2e',
      shirt: '#2f3545',
      shirtShade: '#1d212b',
      pants: '#1f232c',
      accent: '#4fd1c5',
      accessory: 'headset',
    },
  },
  {
    id: 'integration',
    gender: 'F',
    roleTitle: 'Integração',
    heroTitle: 'Maga Escarlate',
    role: 'Diretora de Arte',
    shortRole: 'Arte',
    deskTile: { x: 13, y: 12 },
    deskFurnitureTile: { x: 13, y: 13 },
    visitTile: { x: 14, y: 14 },
    palette: {
      skin: '#f7cbb0',
      skinShade: '#d9a180',
      hair: '#a8442a',
      shirt: '#c94c4c',
      shirtShade: '#8c2d2d',
      pants: '#36558f',
      accent: '#f4c542',
      accessory: 'glasses',
    },
  },
  {
    id: 'review',
    gender: 'F',
    roleTitle: 'Revisão',
    heroTitle: 'Defensora Esmeralda',
    role: 'Diretora de Direitos',
    shortRole: 'Revisão',
    deskTile: { x: 22, y: 12 },
    deskFurnitureTile: { x: 22, y: 13 },
    visitTile: { x: 23, y: 14 },
    palette: {
      skin: '#f5c7a3',
      skinShade: '#d49d74',
      hair: '#6e4228',
      shirt: '#2d8a4e',
      shirtShade: '#1d5e34',
      pants: '#24222e',
      accent: '#f0b6d5',
      accessory: 'scarf',
    },
  },
  {
    id: 'validation',
    gender: 'M',
    roleTitle: 'Validação',
    heroTitle: 'Capitão Escudeiro',
    role: 'Diretor Financeiro',
    shortRole: 'Valid.',
    deskTile: { x: 4, y: 16 },
    deskFurnitureTile: { x: 4, y: 17 },
    visitTile: { x: 5, y: 18 },
    palette: {
      skin: '#f4c8a4',
      skinShade: '#d69e74',
      hair: '#3a3a40',
      shirt: '#4a4e57',
      shirtShade: '#2f3238',
      pants: '#272932',
      accent: '#f8e16c',
      accessory: 'glasses',
    },
  },
  {
    id: 'revision',
    gender: 'M',
    roleTitle: 'Refinamento',
    heroTitle: 'Doutor Místico',
    role: 'Editor Literário',
    shortRole: 'Refin.',
    deskTile: { x: 13, y: 16 },
    deskFurnitureTile: { x: 13, y: 17 },
    visitTile: { x: 14, y: 18 },
    palette: {
      skin: '#f2c399',
      skinShade: '#d1986e',
      hair: '#5c3c24',
      shirt: '#7a5a3a',
      shirtShade: '#543c24',
      pants: '#302b28',
      accent: '#2d8a4e',
      accessory: 'glasses',
    },
  },
  {
    id: 'publication',
    gender: 'F',
    roleTitle: 'Publicação',
    heroTitle: 'Capitã Estrela',
    role: 'Diretora de Marketing',
    shortRole: 'Public.',
    deskTile: { x: 22, y: 16 },
    deskFurnitureTile: { x: 22, y: 17 },
    visitTile: { x: 23, y: 18 },
    palette: {
      skin: '#f5ccb0',
      skinShade: '#d49f7d',
      hair: '#593320',
      shirt: '#a8243b',
      shirtShade: '#751526',
      pants: '#8c1d30',
      accent: '#ffd166',
      accessory: 'tie',
    },
  },
];

// Sorteia nomes únicos por gênero a cada carregamento da aplicação
const malePool = shuffle(MALE_NAMES);
const femalePool = shuffle(FEMALE_NAMES);

export const AGENT_DEFS = BASE_AGENT_DEFS.map((base) => {
  const firstName = base.gender === 'F' ? femalePool.pop() : malePool.pop();
  return {
    ...base,
    firstName,
    name: `${firstName} (${base.roleTitle})`,
    heroName: `${firstName} · ${base.heroTitle}`,
    shortLabel: `${firstName} · ${base.shortRole}`,
  };
});

export const AGENT_BY_ID = Object.fromEntries(AGENT_DEFS.map((a) => [a.id, a]));
