// Limites de tempo dos testes de componente.
// O padrão do Testing Library (1 s em `findBy`/`waitFor`) é curto para a máquina ocupada do CI,
// onde o pytest e o Vitest rodam juntos. Um teste que só passa com a máquina folgada é
// intermitente. Aqui o limite é folgado e o teste ainda falha de verdade se o texto nunca aparecer.
import { configure } from "@testing-library/dom";

configure({ asyncUtilTimeout: 10_000 });
