import { runInteractiveMenu } from './src/interactiveMenu.js';

async function test() {
  const answers = await runInteractiveMenu();
  console.log('\n--- Respostas obtidas no Teste: ---');
  console.log(JSON.stringify(answers, null, 2));
}

test();
