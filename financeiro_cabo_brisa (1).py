import csv
import os
import shutil
from datetime import datetime

ARQUIVO = "financeiro_cabo_brisa.csv"
ARQ_ESTOQUE = "estoque_cabo_brisa.csv"
ARQ_PEDIDOS = "pedidos_cabo_brisa.csv"

CATEGORIAS_ENTRADA = {
    "1": "Venda",
    "2": "Mensalidade de manutenção",
    "3": "Serviço extra",
}

CATEGORIAS_SAIDA = {
    "1": "Domínio",
    "2": "Hospedagem",
    "3": "Canva / Ferramenta",
    "4": "Anúncio",
    "5": "Outro custo do site",
}

CAMPOS_FINANCEIRO = ["data", "tipo", "categoria", "descricao", "valor"]
CAMPOS_ESTOQUE = ["produto", "quantidade", "preco"]
CAMPOS_PEDIDOS = ["data", "cliente", "endereco", "produto", "quantidade", "valor", "pagamento", "status"]
STATUS_PEDIDO = ["recebido", "preparando", "saiu para entrega", "entregue", "cancelado"]


def inicializar_arquivo():
    if not os.path.exists(ARQUIVO):
        with open(ARQUIVO, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, delimiter=";", quoting=csv.QUOTE_MINIMAL)
            writer.writerow(CAMPOS_FINANCEIRO)


def ler_valor(mensagem):
    while True:
        bruto = input(mensagem).strip().replace("R$", "").strip()
        # Aceita 150, 49.90, 49,90 e 1.500,00 (ponto de milhar + vírgula decimal)
        if "," in bruto:
            bruto = bruto.replace(".", "").replace(",", ".")
        try:
            valor = float(bruto)
            if valor <= 0:
                print("Digite um valor maior que zero.")
                continue
            return valor
        except ValueError:
            print("Valor inválido. Use apenas números (ex.: 150, 49.90 ou 1.500,00).")


def ler_inteiro(mensagem, minimo=1):
    while True:
        try:
            n = int(input(mensagem).strip())
            if n >= minimo:
                return n
        except ValueError:
            pass
        print(f"Digite um número inteiro a partir de {minimo}.")


def ler_mes_ano():
    while True:
        mes_ano = input("Digite o mês/ano (MM/AAAA, ex.: 12/2026): ").strip()
        try:
            return datetime.strptime(mes_ano, "%m/%Y").strftime("%m/%Y")
        except ValueError:
            print("Formato inválido. Use MM/AAAA (ex.: 12/2026).")


def fazer_backup(arquivo=ARQUIVO):
    if not os.path.exists(arquivo):
        return
    os.makedirs("backups", exist_ok=True)
    base = os.path.splitext(os.path.basename(arquivo))[0]
    carimbo = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    shutil.copy2(arquivo, os.path.join("backups", f"{base}_{carimbo}.csv"))
    # Mantém os 20 backups mais recentes de cada arquivo
    antigos = sorted(a for a in os.listdir("backups") if a.startswith(base + "_") and a.endswith(".csv"))
    for antigo in antigos[:-20]:
        os.remove(os.path.join("backups", antigo))


def registrar_movimento(tipo, categoria, descricao, valor, data=None):
    data = data or datetime.now().strftime("%d/%m/%Y %H:%M")
    # QUOTE_MINIMAL coloca aspas na descrição se ela tiver ; ou quebra de linha,
    # então o CSV não quebra ao abrir no Excel/planilha.
    descricao = descricao.replace("\r", " ").replace("\n", " ").strip()
    with open(ARQUIVO, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";", quoting=csv.QUOTE_MINIMAL)
        writer.writerow([data, tipo, categoria, descricao, f"{valor:.2f}"])
    fazer_backup()
    print(f"\n[OK] Registrado: {tipo} | {categoria} | R$ {valor:.2f}")


def escolher_categoria(opcoes, titulo):
    print(f"\n--- {titulo} ---")
    for chave, nome in opcoes.items():
        print(f"  {chave} - {nome}")
    while True:
        escolha = input("Escolha o número: ").strip()
        if escolha in opcoes:
            return opcoes[escolha]
        print("Opção inválida.")


def carregar_lancamentos():
    if not os.path.exists(ARQUIVO):
        return []
    with open(ARQUIVO, mode="r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def extrair_mes_ano(data_str):
    try:
        dt = datetime.strptime(data_str.strip(), "%d/%m/%Y %H:%M")
        return dt.strftime("%m/%Y")
    except ValueError:
        partes = data_str.split("/")
        if len(partes) >= 3:
            ano = partes[2].split(" ")[0]
            return f"{partes[1].zfill(2)}/{ano}"
        return ""


def imprimir_resumo(lancamentos, titulo):
    total_entradas = 0.0
    total_saidas = 0.0
    total_retiradas = 0.0
    por_categoria = {}

    for item in lancamentos:
        valor = float(item["valor"])
        tipo = item["tipo"]
        cat = item["categoria"]

        if tipo == "Entrada":
            total_entradas += valor
        elif tipo == "Saída":
            total_saidas += valor
        elif tipo == "Retirada pessoal":
            total_retiradas += valor

        chave = f"{tipo} - {cat}"
        por_categoria[chave] = por_categoria.get(chave, 0.0) + valor

    lucro_real = total_entradas - total_saidas
    saldo_caixa_site = lucro_real - total_retiradas
    margem = (lucro_real / total_entradas * 100) if total_entradas > 0 else 0.0
    pct_retirado = (total_retiradas / lucro_real * 100) if lucro_real > 0 else 0.0

    print("\n" + "=" * 50)
    print(f"  {titulo}")
    print("=" * 50)
    print(f"Total de Entradas (site):      R$ {total_entradas:>10.2f}")
    print(f"Total de Saídas (custos):      R$ {total_saidas:>10.2f}")
    print("-" * 50)
    print(f"LUCRO REAL DO PERÍODO:         R$ {lucro_real:>10.2f} ({margem:.1f}% das entradas)")
    print(f"Retiradas pro seu bolso:       R$ {total_retiradas:>10.2f} ({pct_retirado:.1f}% do lucro)")
    print("-" * 50)
    print(f"SALDO EM CAIXA DO PERÍODO:     R$ {saldo_caixa_site:>10.2f}")
    print("=" * 50)

    if por_categoria:
        print("\nDetalhamento por categoria:")
        for chave, soma in sorted(por_categoria.items()):
            print(f"  • {chave}: R$ {soma:.2f}")
    else:
        print("\nNenhum lançamento encontrado nesse recorte.")


def resumo_por_mes():
    lancamentos = carregar_lancamentos()
    if not lancamentos:
        print("\nNenhum lançamento registrado ainda.")
        return

    mes_ano = ler_mes_ano()
    filtrados = [
        item for item in lancamentos if extrair_mes_ano(item["data"]) == mes_ano
    ]
    imprimir_resumo(filtrados, f"RESUMO MENSAL ({mes_ano}) — CABO BRISA")


def listar_meses_disponiveis():
    lancamentos = carregar_lancamentos()
    meses = sorted(
        {extrair_mes_ano(item["data"]) for item in lancamentos if extrair_mes_ano(item["data"])},
        key=lambda m: datetime.strptime(m, "%m/%Y"),
    )
    if not meses:
        print("\nNenhum mês com lançamentos ainda.")
        return

    print("\n--- MESES COM MOVIMENTAÇÃO ---")
    for m in meses:
        do_mes = [i for i in lancamentos if extrair_mes_ano(i["data"]) == m]
        entradas = sum(float(i["valor"]) for i in do_mes if i["tipo"] == "Entrada")
        saidas = sum(float(i["valor"]) for i in do_mes if i["tipo"] == "Saída")
        retiradas = sum(float(i["valor"]) for i in do_mes if i["tipo"] == "Retirada pessoal")
        lucro = entradas - saidas
        print(
            f"  {m} | Entradas: R$ {entradas:7.2f} | "
            f"Saídas: R$ {saidas:7.2f} | Lucro: R$ {lucro:7.2f} | "
            f"Retiradas: R$ {retiradas:7.2f}"
        )


def listar_ultimos(quantidade=10):
    lancamentos = carregar_lancamentos()
    if not lancamentos:
        print("\nNenhum lançamento encontrado.")
        return

    print(f"\n--- ÚLTIMOS {min(quantidade, len(lancamentos))} LANÇAMENTOS ---")
    for item in lancamentos[-quantidade:]:
        print(
            f"[{item['data']}] {item['tipo']:16} | "
            f"{item['categoria']:26} | R$ {float(item['valor']):>8.2f} | "
            f"{item['descricao']}"
        )


def _ler_csv(arq, campos):
    if not os.path.exists(arq):
        with open(arq, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=campos, delimiter=";").writeheader()
        return []
    with open(arq, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def _gravar_csv(arq, campos, linhas):
    with open(arq, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, delimiter=";", quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        w.writerows(linhas)
    fazer_backup(arq)


def _descricao_pedido(p):
    texto = f"Pedido {p['cliente']} - {p['produto']} x{p['quantidade']}"
    return texto.replace("\r", " ").replace("\n", " ").strip()


def _e_venda_do_pedido(lanc, p):
    return (lanc["tipo"] == "Entrada" and lanc["categoria"] == "Venda"
            and lanc["descricao"] == _descricao_pedido(p)
            and float(lanc["valor"]) == float(p["valor"]))


def _achar(itens, confere, data):
    # Prefere a mesma data/hora; senão, o mais recente que confere
    candidatos = [n for n, i in enumerate(itens) if confere(i)]
    exatos = [n for n in candidatos if itens[n]["data"] == data]
    return (exatos or candidatos or [None])[-1]


def _devolver_estoque(p):
    estoque = _ler_csv(ARQ_ESTOQUE, CAMPOS_ESTOQUE)
    for i in estoque:
        if i["produto"].lower() == p["produto"].lower():
            i["quantidade"] = str(int(i["quantidade"]) + int(p["quantidade"]))
            _gravar_csv(ARQ_ESTOQUE, CAMPOS_ESTOQUE, estoque)
            print(f"[OK] {p['quantidade']} un. de {p['produto']} voltaram ao estoque")
            return
    print(f"[AVISO] {p['produto']} não está no estoque; ajuste manualmente.")


def excluir_ultimo():
    lancamentos = carregar_lancamentos()
    if not lancamentos:
        print("\nNenhum lançamento para excluir")
        return
    ultimo = lancamentos[-1]
    print("\n--- ÚLTIMO LANÇAMENTO ---")
    print(f"Data: {ultimo['data']}")
    print(f"Tipo: {ultimo['tipo']}")
    print(f"Categoria: {ultimo['categoria']}")
    print(f"Descrição: {ultimo['descricao']}")
    print(f"Valor: R$ {float(ultimo['valor']):.2f}")

    pedidos = _ler_csv(ARQ_PEDIDOS, CAMPOS_PEDIDOS)
    ativos = [p for p in pedidos if p["status"].strip().lower() != "cancelado"]
    n = _achar(ativos, lambda p: _e_venda_do_pedido(ultimo, p), ultimo["data"])
    if n is not None:
        print("Essa venda veio de um pedido: ele será cancelado e o estoque devolvido.")

    if input("Excluir esse lançamento? (s/n): ").strip().lower() != "s":
        print("\nExclusão cancelada.")
        return
    _gravar_csv(ARQUIVO, CAMPOS_FINANCEIRO, lancamentos[:-1])
    print("\n[OK] Lançamento excluído")
    if n is not None:
        ativos[n]["status"] = "cancelado"
        _gravar_csv(ARQ_PEDIDOS, CAMPOS_PEDIDOS, pedidos)
        _devolver_estoque(ativos[n])


def ver_estoque():
    linhas = _ler_csv(ARQ_ESTOQUE, CAMPOS_ESTOQUE)
    if not linhas:
        print("\nEstoque vazio. Use a opção 11 para cadastrar produto.")
        return
    print("\n--- ESTOQUE ---")
    for i in linhas:
        alerta = "  <-- ACABOU" if int(i["quantidade"]) <= 0 else ("  <-- acabando" if int(i["quantidade"]) <= 3 else "")
        print(f"{i['produto']}: {i['quantidade']} un. | R$ {float(i['preco']):.2f}{alerta}")


def cadastrar_produto():
    linhas = _ler_csv(ARQ_ESTOQUE, CAMPOS_ESTOQUE)
    nome = input("Produto: ").strip()
    if not nome:
        print("\nNome vazio.")
        return
    qtd = ler_inteiro("Quantidade em estoque: ", 0)
    preco = ler_valor("Preço (R$): ")
    for i in linhas:
        if i["produto"].lower() == nome.lower():
            i["quantidade"] = str(qtd)
            i["preco"] = f"{preco:.2f}"
            break
    else:
        linhas.append({"produto": nome, "quantidade": str(qtd), "preco": f"{preco:.2f}"})
    _gravar_csv(ARQ_ESTOQUE, CAMPOS_ESTOQUE, linhas)
    print("\n[OK] Produto salvo no estoque")


def novo_pedido():
    estoque = _ler_csv(ARQ_ESTOQUE, CAMPOS_ESTOQUE)
    if not estoque:
        print("\nCadastre produto no estoque primeiro (opção 11).")
        return
    ver_estoque()
    nome = input("Produto do pedido: ").strip()
    item = next((i for i in estoque if i["produto"].lower() == nome.lower()), None)
    if not item:
        print("\nProduto não encontrado no estoque.")
        return
    qtd = ler_inteiro("Quantidade: ")
    if int(item["quantidade"]) < qtd:
        print(f"\nEstoque insuficiente: só tem {item['quantidade']}.")
        return
    cliente = input("Cliente: ").strip()
    endereco = input("Endereço: ").strip()
    pagamento = input("Pagamento (Pix/cartão/dinheiro): ").strip() or "Pix"
    valor = qtd * float(item["preco"])
    item["quantidade"] = str(int(item["quantidade"]) - qtd)
    _gravar_csv(ARQ_ESTOQUE, CAMPOS_ESTOQUE, estoque)
    pedidos = _ler_csv(ARQ_PEDIDOS, CAMPOS_PEDIDOS)
    pedido = {"data": datetime.now().strftime("%d/%m/%Y %H:%M"), "cliente": cliente, "endereco": endereco,
              "produto": item["produto"], "quantidade": str(qtd), "valor": f"{valor:.2f}",
              "pagamento": pagamento, "status": "recebido"}
    pedidos.append(pedido)
    _gravar_csv(ARQ_PEDIDOS, CAMPOS_PEDIDOS, pedidos)
    registrar_movimento("Entrada", "Venda", _descricao_pedido(pedido), valor, pedido["data"])
    print(f"[OK] Pedido registrado: R$ {valor:.2f} | status recebido | estoque baixado")


def ver_pedidos():
    pedidos = _ler_csv(ARQ_PEDIDOS, CAMPOS_PEDIDOS)
    if not pedidos:
        print("\nNenhum pedido ainda.")
        return
    print("\n--- PEDIDOS ---")
    for n, i in enumerate(pedidos, 1):
        print(f"{n}. [{i['data']}] {i['cliente']} | {i['produto']} x{i['quantidade']} | R$ {float(i['valor']):.2f} | {i['pagamento']} | {i['status']} | {i['endereco']}")
    escolha = input("\nNúmero para mudar status (Enter para voltar): ").strip()
    if not (escolha.isdigit() and 1 <= int(escolha) <= len(pedidos)):
        return
    pedido = pedidos[int(escolha) - 1]
    if pedido["status"].strip().lower() == "cancelado":
        print("\nPedido cancelado não pode ser reaberto. Faça um novo pedido.")
        return
    novo = input(f"Novo status ({' / '.join(STATUS_PEDIDO)}): ").strip().lower()
    if not novo:
        return
    if novo not in STATUS_PEDIDO:
        print("\nStatus inválido. Nada foi alterado.")
        return
    if novo == "cancelado":
        if input("Cancelar devolve o estoque e apaga a venda. Confirma? (s/n): ").strip().lower() != "s":
            return
    pedido["status"] = novo
    _gravar_csv(ARQ_PEDIDOS, CAMPOS_PEDIDOS, pedidos)
    print("\n[OK] Status atualizado")
    if novo == "cancelado":
        _devolver_estoque(pedido)
        lancamentos = carregar_lancamentos()
        n = _achar(lancamentos, lambda l: _e_venda_do_pedido(l, pedido), pedido["data"])
        if n is None:
            print("[AVISO] Venda não encontrada no financeiro; confira manualmente.")
        else:
            del lancamentos[n]
            _gravar_csv(ARQUIVO, CAMPOS_FINANCEIRO, lancamentos)
            print("[OK] Venda removida do financeiro")


def ler_data_lancamento():
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    bruto = input(f"Data (Enter para agora [{agora}] ou DD/MM/AAAA): ").strip()
    if not bruto:
        return agora
    for formato in ("%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            dt = datetime.strptime(bruto, formato)
            if formato == "%d/%m/%Y":
                dt = dt.replace(hour=12, minute=0)
            return dt.strftime("%d/%m/%Y %H:%M")
        except ValueError:
            continue
    print("Data inválida; usando data e hora atuais.")
    return agora


def buscar_lancamentos():
    termo = input("Buscar por descrição ou categoria: ").strip().lower()
    if not termo:
        print("\nTermo vazio.")
        return
    encontrados = [i for i in carregar_lancamentos() if termo in i["descricao"].lower() or termo in i["categoria"].lower()]
    if not encontrados:
        print(f"\nNenhum lançamento encontrado para '{termo}'.")
        return
    total = sum(float(i["valor"]) for i in encontrados)
    print(f"\n--- RESULTADOS ({len(encontrados)}) | Soma bruta: R$ {total:.2f} ---")
    for item in encontrados:
        print(f"[{item['data']}] {item['tipo']:16} | {item['categoria']:26} | R$ {float(item['valor']):>8.2f} | {item['descricao']}")


def menu():
    inicializar_arquivo()
    while True:
        print("\n=== CONTROLE FINANCEIRO — CABO BRISA ===")
        print("1 - Registrar Entrada (venda, mensalidade, extra)")
        print("2 - Registrar Saída (domínio, hospedagem, Canva, anúncio)")
        print("3 - Registrar Retirada Pessoal (tirar lucro pro seu bolso)")
        print("4 - Ver Saldo e Lucro Geral (acumulado)")
        print("5 - Filtrar por mês (MM/AAAA)")
        print("6 - Comparar todos os meses")
        print("7 - Ver últimos lançamentos")
        print("8 - Excluir último lançamento")
        print("9 - Buscar lançamentos")
        print("10 - Ver estoque")
        print("11 - Cadastrar/atualizar produto")
        print("12 - Novo pedido (baixa estoque e lança venda)")
        print("13 - Ver pedidos / mudar status de entrega")
        print("0 - Sair")

        opcao = input("\nOpção: ").strip()

        if opcao == "1":
            cat = escolher_categoria(CATEGORIAS_ENTRADA, "CATEGORIA DE ENTRADA")
            desc = input("Descrição (ex.: Cliente João / Manutenção jan): ").strip()
            valor = ler_valor("Valor (R$): ")
            registrar_movimento("Entrada", cat, desc, valor, ler_data_lancamento())

        elif opcao == "2":
            cat = escolher_categoria(CATEGORIAS_SAIDA, "CATEGORIA DE SAÍDA")
            desc = input("Descrição (ex.: Registro.br / Canva Pro): ").strip()
            valor = ler_valor("Valor (R$): ")
            registrar_movimento("Saída", cat, desc, valor, ler_data_lancamento())

        elif opcao == "3":
            desc = input("Descrição da retirada (ex.: Meu salário / saque): ").strip()
            valor = ler_valor("Valor retirado do caixa do site (R$): ")
            registrar_movimento("Retirada pessoal", "Transferência p/ pessoal", desc, valor, ler_data_lancamento())

        elif opcao == "4":
            imprimir_resumo(carregar_lancamentos(), "RESUMO GERAL (ACUMULADO) — CABO BRISA")

        elif opcao == "5":
            resumo_por_mes()

        elif opcao == "6":
            listar_meses_disponiveis()

        elif opcao == "7":
            listar_ultimos()

        elif opcao == "8":
            excluir_ultimo()

        elif opcao == "9":
            buscar_lancamentos()

        elif opcao == "10":
            ver_estoque()

        elif opcao == "11":
            cadastrar_produto()

        elif opcao == "12":
            novo_pedido()

        elif opcao == "13":
            ver_pedidos()

        elif opcao == "0":
            print("\nFechando... Seus dados ficaram salvos em:", ARQUIVO)
            break
        else:
            print("Opção inválida.")


if __name__ == "__main__":
    menu()
