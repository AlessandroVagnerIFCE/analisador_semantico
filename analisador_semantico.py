#Analisador semântico
#Autor: Alessandro Vagner Lyra Rodrigues
#Feito como trabalho da disciplina de Compiladores
#Data: 05/12/2026
#Testado com Python versão 3.12.3

#Lê um código em Java utilizando os analisadores léxico e sintático desenvolvidos anteriormente
#Indica se houver algum erro semântico e gera o código intermediário caso não hajam erros

#OBS: É recomendado criar uma instância separada do analisador semântico para cada arquivo a ser analisado
#Isso garante que cada instância tenha sua própria tabela de símbolos e código intermediário gerado
#Pensei em adicionar um método para limpar esses dados antes de realizar outra análise, mas optei por não fazer isso

from analisador_sintatico import AnalisadorSintatico
#from btree import BinTree
#from btree_node import Node

#Árvore que foi utilizada previamente, antes de decidir fazer a análise sem ela
#class Tree():
#    def __init__(self, root = None):
#            self.root = root
#
#    def printTree(self):
#        print(self.root)
#        for child in self.root.children:
#            child.printChildren(0)
            
#class TreeNode():
#    def __init__(self, data):
#        self.data = data
#        self.children = []
#        self.father = None
#
#    def addChild(self, data):
#        newNode = TreeNode(data)
#        self.children.append(newNode)
#        newNode.father = self
#
#        return newNode

#    def printChildren(self, level):
#        print(level)
#        print(self.data)
#        print(self.children)
#        for child in self.children:
#            child.printChildren(level+1)


class AnalisadorSemantico():
    def __init__(self):
        #Exportar para um arquivo, mude para False para desabilitar
        self.export_to_file = True

        #Atributos referentes aos dados necessários para realizar a análise
        #self.tree = Tree(TreeNode("PROG"))
        #self.current_tree_node = self.tree.root
        self.buffer = []
        self.token_buffer = []
        self.offset = 0
        self.tabela_simbolos = {}
        self.char_width = 2 #Tamanho do char em java
        self.int_width = 4
        self.float_width = 8
        self.type_priority = ["float", "int", "char"]

        self.error_flag = False #Flag de segurança para indicar que houve um erro

        #Variáveis temporárias
        self.temp_var = "t"
        self.temp_var_count = 1

        #Rótulos para utilizar na geração do código intermediário envolvendo a instrução "goto"
        self.goto_count = 1
        self.goto_labels = []

        #Lista que armazena o código intermediário gerado
        self.codigo_gerado = []

        #Padrões para classificar as instruções e realizar a devida análise
        self.patterns = {"intID=NUM_INT":"DECL INT",
                         "floatID=NUM_FLOAT":"DECL FLOAT",
                         "charID=LITERAL_STRING":"DECL CHAR",
                         "intID":"DECL INT",
                         "floatID":"DECL FLOAT",
                         "charID":"DECL CHAR",
                         "ID=NUM_INT":"ATRIB INT",
                         "ID=NUM_FLOAT":"ATRIB FLOAT",
                         "ID=LITERAL_STRING":"ATRIB STRING", #OBS: O Python não diferencia char de string
                         "publicclassID":"CLASS",
                         "publicstaticvoidIDLPARENRPAREN":"FUNC",
                         "RBRACE":"BLOCK_END",
                         "ID=ID":"ATRIB",
                         "NUM_INT":"NUM_INT",
                         "NUM_FLOAT":"NUM_FLOAT",
                         "CHAR":"CHAR",
                         "LPARENNUM_INT":"NUM_INT",
                         "LPARENNUM_FLOAT":"NUM_FLOAT",
                         "LPARENCHAR":"CHAR",
                         "NUM_INTRPAREN":"NUM_INT",
                         "NUM_FLOATRPAREN":"NUM_FLOAT",
                         "CHARRPAREN":"CHAR",
                         }
        
    def __gerar_codigo_intermediario__(self, var1, var2, op, cast = False):
        codigo = ""
        if (op == "ATRIB"):
            codigo += str(var1)
            codigo += " = "
            if (cast == True):
                tipo_var1 = self.tabela_simbolos[var1][0]
                codigo += str(tipo_var1)
                codigo += "("
                codigo += str(var2)
                codigo += ")"
            else:
                codigo += str(var2)
        elif (op == "CAST_FLOAT"):
            codigo += str(var1)
            codigo += " = float("
            codigo += str(var2)
            codigo += ")"
        elif (op == "CAST_INT"):
            codigo += str(var1)
            codigo += " = int("
            codigo += str(var2)
            codigo += ")"
        elif (op == "CAST_CHAR"):
            codigo += str(var1)
            codigo += " = char("
            codigo += str(var2)
            codigo += ")"
        elif (op == "COND_FALSE"):
            codigo += "if False "
            codigo += str(var1)
            codigo += " goto "
            codigo += str(var2)
        elif (op == "COND_TRUE"):
            codigo += "if True "
            codigo += str(var1)
            codigo += " goto "
            codigo += str(var2)
        elif (op == "GOTO"):
            codigo += "goto "
            codigo += str(var2)
        elif (op == "LABEL"):
            codigo += str(var2)
            codigo += ":"
        self.codigo_gerado.append(codigo)
        #print(codigo)
        return codigo
        
    def __analisar_condicional__(self, expr, tokens = None):
        #print("Análise de condicional")
        #print(expr)
        index = 0
        aux = []
        aux_tokens = []
        new_expr = []

        if ((len(expr) <= 3) and (tokens == None)):
            expr_string = "" 
            if (expr[0] == "if"):
                expr_string = "L"
                expr_string += str(self.goto_count)
                self.goto_labels.append(expr_string)
                self.goto_count += 1
                if (expr[1] == "!"):
                    self.__gerar_codigo_intermediario__(self.temp_var, expr_string, "COND_TRUE")
                    return True
                self.__gerar_codigo_intermediario__(self.temp_var, expr_string, "COND_FALSE")
            elif (expr[1] in "| & < > >= <= || == && != !"):
                expr_string += expr[0]
                expr_string += " "
                expr_string += expr[1]
                expr_string += " "
                expr_string += expr[2]
                self.__gerar_codigo_intermediario__(self.temp_var, expr_string, "ATRIB")
                self.temp_var_count += 1
            return True
        
        if ("LPAREN" in expr): #Prioridade aos parênteses
            index2 = expr.index("LPAREN")
            paren_start = index2
            index2 +=1
            while not (expr[index2] == "RPAREN"):
                aux.append(expr[index2])
                aux_tokens.append(tokens[index2])
                index2 += 1
            expr[index2] = self.temp_var
            tokens[index2] = ("TEMP_VAR", self.temp_var)
            del expr[paren_start:index2]
            del tokens[paren_start:index2]
            #print("Nova expressão")
            #print(expr)
            self.__analisar_condicional__(aux, aux_tokens)
            aux = []
            aux_tokens = []

        while (index < len(expr)):
            if (expr[index] == "if"):
                new_expr.append(expr[index])
            elif (expr[index] == "ID"):
                var_name = tokens[index][1]
                if (var_name in self.tabela_simbolos.keys()):
                    var_type = self.tabela_simbolos[var_name][0]
                    new_expr.append(var_name)
                else:
                    print("\n")
                    print("Variável não declarada:")
                    print(var_name)
                    self.error_flag = True
                    return False
            elif (expr[index] == "NUM_INT") or (expr[index] == "NUM_FLOAT"):
                val_num = tokens[index][1]
                new_expr.append(val_num)
            elif (expr[index] in "| & < > >= <= || == && != !"):
                new_expr.append(expr[index])
            elif (tokens[index][0] == "TEMP_VAR"):
                #print(tokens)
                new_expr.append(tokens[index][1])
            elif (expr[index] == "LBRACE"):
                pass
            else:
                print("\n")
                print("Expressão condicional inválida")
                self.error_flag = True
                return False
            index += 1

        if (len(new_expr) > 0):
            #print("New expr condicional")
            #print(new_expr)
            self.__analisar_condicional__(new_expr)

    def __analisar_aritmetica__(self, expr, tokens = None):
        #print(expr)
        #print(tokens)
        index = 0
        var_name = None
        var_type = None
        second_var_name = None
        second_var_type = None
        new_expr = []
        #atrib_flag = False
        pending_cast = None
        

        #Buffers para recursão
        aux = []
        aux_tokens = []

        #Variável temporária
        self.temp_var = "t"
        self.temp_var += str(self.temp_var_count)

        if ((len(expr) <= 3) and (tokens == None)):
            expr_string = ""
            if (expr[1] == "=" or expr[1] == " = "):
                self.__gerar_codigo_intermediario__(expr[0], expr[2], "ATRIB")
            else:
                for item in expr:
                    expr_string += item
                self.__gerar_codigo_intermediario__(self.temp_var, expr_string, "ATRIB")
                self.temp_var_count += 1
            #print(self.temp_var)
            #print("Código intermediário gerado")
            return True
        if (len(expr) > 0):
            if (expr[0] == "ID"):
                var_name = tokens[0][1]
                if (var_name in self.tabela_simbolos.keys()):
                    var_type = self.tabela_simbolos[var_name][0]
                    if (expr[1] == "="):
                        #atrib_flag = True
                        if ("NUM_FLOAT" in expr) and (not (var_type == "float")):
                            print("\n")
                            print("Erro de tipo")
                            print("Valor do tipo float em expressão aritmética que será atribuída a uma variável do tipo int")
                            self.error_flag = True
                            return False
                        elif ((var_type == "float") and (not ("NUM_FLOAT" in expr))):
                            pending_cast = "CAST_FLOAT"
                    elif (("NUM_FLOAT" in expr) and (not (var_type == "float"))): #Cast
                        self.__gerar_codigo_intermediario__(self.temp_var, var_name, "CAST_FLOAT", True)
                        self.temp_var_count += 1
                        expr[0] = self.temp_var
                        tokens[0] = ("TEMP_VAR", self.temp_var)
                        self.temp_var = "t"
                        self.temp_var += str(self.temp_var_count)
                else:
                    print("\n")
                    print("Variável não declarada:")
                    print(var_name)
                    self.error_flag = True
                    return False
            if ("LPAREN" in expr): #Prioridade aos parênteses
                index2 = expr.index("LPAREN")
                paren_start = index2
                index2 +=1
                while not (expr[index2] == "RPAREN"):
                    aux.append(expr[index2])
                    aux_tokens.append(tokens[index2])
                    index2 += 1
                expr[index2] = self.temp_var
                tokens[index2] = ("TEMP_VAR", self.temp_var)
                del expr[paren_start:index2]
                del tokens[paren_start:index2]
                #print("Nova expressão")
                #print(expr)
                self.__analisar_aritmetica__(aux, aux_tokens)
                aux = []
                aux_tokens = []
            #Prioridade para multiplicação e divisão
            if (len(expr) > 3):
                if ("/" in expr):
                    index2 = expr.index("/")
                    valor1 = expr[index2 - 1]
                    valor2 = expr[index2 + 1]
                    token1 = tokens[index2 - 1]
                    token2 = tokens[index2 + 1]
                    aux.append(valor1)
                    aux.append(expr[index2])
                    aux.append(valor2)
                    aux_tokens.append(token1)
                    aux_tokens.append(tokens[index2])
                    aux_tokens.append(token2)
                    #print("teste2")
                    #print(aux)
                    #print(aux_tokens)
                    #if (valor1 == ("NUM_INT" or "NUM_FLOAT" or "ID")) and (valor2 == ("NUM_INT" or "NUM_FLOAT" or "ID")):
                    self.__analisar_aritmetica__(aux, aux_tokens)
                    aux = []
                    aux_tokens = []
                    expr[index2 + 1] = self.temp_var
                    tokens[index2 + 1] = ("TEMP_VAR", self.temp_var)
                    del expr[(index2 - 1):(index2 + 1)]
                    del tokens[(index2 - 1):(index2 + 1)]
                if ("*" in expr):
                    index2 = expr.index("*")
                    valor1 = expr[index2 - 1]
                    valor2 = expr[index2 + 1]
                    token1 = tokens[index2 - 1]
                    token2 = tokens[index2 + 1]
                    aux.append(valor1)
                    aux.append(expr[index2])
                    aux.append(valor2)
                    aux_tokens.append(token1)
                    aux_tokens.append(tokens[index2])
                    aux_tokens.append(token2)
                    #print("teste")
                    #print(aux)
                    #print(aux_tokens)
                    #if (valor1 == ("NUM_INT" or "NUM_FLOAT" or "ID")) and (valor2 == ("NUM_INT" or "NUM_FLOAT" or "ID")):
                    self.__analisar_aritmetica__(aux, aux_tokens)
                    aux = []
                    aux_tokens = []
                    expr[index2 + 1] = self.temp_var
                    tokens[index2 + 1] = ("TEMP_VAR", self.temp_var)
                    #print(self.temp_var)
                    del expr[(index2 - 1):(index2 + 1)]
                    del tokens[(index2 - 1):(index2 + 1)]
                    #print(expr)
                if ("+" in expr):
                    index2 = expr.index("+")
                    valor1 = expr[index2 - 1]
                    valor2 = expr[index2 + 1]
                    token1 = tokens[index2 - 1]
                    token2 = tokens[index2 + 1]
                    aux.append(valor1)
                    aux.append(expr[index2])
                    aux.append(valor2)
                    aux_tokens.append(token1)
                    aux_tokens.append(tokens[index2])
                    aux_tokens.append(token2)
                    #print("teste2")
                    #print(aux)
                    #print(aux_tokens)
                    #if (valor1 == ("NUM_INT" or "NUM_FLOAT" or "ID")) and (valor2 == ("NUM_INT" or "NUM_FLOAT" or "ID")):
                    self.__analisar_aritmetica__(aux, aux_tokens)
                    aux = []
                    aux_tokens = []
                    expr[index2 + 1] = self.temp_var
                    tokens[index2 + 1] = ("TEMP_VAR", self.temp_var)
                    del expr[(index2 - 1):(index2 + 1)]
                    del tokens[(index2 - 1):(index2 + 1)]
                if ("-" in expr):
                    index2 = expr.index("-")
                    valor1 = expr[index2 - 1]
                    valor2 = expr[index2 + 1]
                    token1 = tokens[index2 - 1]
                    token2 = tokens[index2 + 1]
                    aux.append(valor1)
                    aux.append(expr[index2])
                    aux.append(valor2)
                    aux_tokens.append(token1)
                    aux_tokens.append(tokens[index2])
                    aux_tokens.append(token2)
                    #print("teste2")
                    #print(aux)
                    #print(aux_tokens)
                    #if (valor1 == ("NUM_INT" or "NUM_FLOAT" or "ID")) and (valor2 == ("NUM_INT" or "NUM_FLOAT" or "ID")):
                    self.__analisar_aritmetica__(aux, aux_tokens)
                    aux = []
                    aux_tokens = []
                    expr[index2 + 1] = self.temp_var
                    tokens[index2 + 1] = ("TEMP_VAR", self.temp_var)
                    del expr[(index2 - 1):(index2 + 1)]
                    del tokens[(index2 - 1):(index2 + 1)]

            while (index < len(expr)):
                valor_atual = expr[index]
                if ((valor_atual == "NUM_INT") or (valor_atual == "NUM_FLOAT")):
                    valor_num = tokens[index][1]
                    new_expr.append(valor_num)
                elif (valor_atual == "ID"):
                    second_var_name = tokens[index][1]
                    if second_var_name == var_name:
                        new_expr.append(second_var_name)
                    elif (second_var_name in self.tabela_simbolos.keys()):
                        second_var_type = self.tabela_simbolos[second_var_name][0]
                        if (self.type_priority.index(var_type) <= self.type_priority.index(second_var_type)):
                            new_expr.append(second_var_name)
                        else:
                            print("\n")
                            print("Erro de tipo")
                            print("Operação aritmética entre variáveis de tipo incompatível")
                            print(var_name, var_type)
                            print(second_var_name, second_var_type)
                            self.error_flag = True
                            return False
                    else:
                        print("\n")
                        print("Variável não declarada:")
                        print(second_var_name)
                        self.error_flag = True
                        return False
                elif (valor_atual in "+-*/="):
                    operador = " "
                    operador += valor_atual
                    operador += " "
                    new_expr.append(operador)
                elif (tokens[index][0] == "TEMP_VAR"):
                    #print(tokens)
                    new_expr.append(tokens[index][1])
                index += 1

        if (len(new_expr) > 0):
            #print("New expr")
            #print(new_expr)
            if not (pending_cast == None) and (len(new_expr) == 3):
                #print("Há um cast pendente na expressão")
                #print("Realizando cast")
                self.temp_var = "t"
                self.temp_var += str(self.temp_var_count)
                self.__gerar_codigo_intermediario__(self.temp_var, new_expr[2], pending_cast, True)
                new_expr[2] = self.temp_var
                self.temp_var_count += 1
                #print("Nova expressão com cast:")
                #print(new_expr)
            self.__analisar_aritmetica__(new_expr)

    #Método antigo, que não deve ser utilizado
    #def analisar_expr_aritmetica(self, expr1, expr2):
        #print("Iniciando análise aritmética")
        #print(expr1)
        #print(expr2)
        #self.buffer = expr1
        #self.analisar_buffer()
        #self.old_node = self.current_tree_node #Talvez precise alterar isso. Caso hajam erros, testar se é isso
        #self.current_tree_node = self.current_tree_node.addChild(expr2[0])
        #self.current_tree_node = self.current_tree_node.addChild("EXPR")
        #self.buffer = expr2[1:]
        #self.analisar_buffer()
        #for item in expr3:
            #if item in "+-*/":
                #item_index = expr3.index(item)
                #temp = expr3[:item_index]
                #temp2 = expr3[item_index:]
                #self.analisar_expr_aritmetica(temp, temp2)
                #break

    def __analisar_buffer__(self):
        buffer_string = ""
        #print(self.buffer) #Demonstração do funcionamento do buffer
        #print(self.token_buffer)

        for i in range(len(self.buffer)):
        #for item in self.buffer:
            #print(item)
            item = self.buffer[i]
            if (not ((item == "SEMICOLON") or (item == "LBRACE"))):
                buffer_string += item
            #print(buffer_string)
        #buffer_string = buffer_string.replace("\n", "")
        #buffer_string = buffer_string.strip()
        #print(buffer_string)

        if buffer_string in self.patterns.keys():
            #print("YES")
            pattern = self.patterns[buffer_string]
            #print("\n")
            #print(pattern)
            #print(self.current_tree_node.data)
            #print(self.current_tree_node.children)

            #Declarações de variáveis e atualização da tabela de símbolos
            if (pattern == "DECL CHAR"):
                var_name = self.token_buffer[1][1]
                if (var_name in self.tabela_simbolos.keys()):
                    print("\n")
                    print("Erro: Variável já declarada")
                    print("Variável:")
                    print(var_name)
                    self.error_flag = True
                    return False
                self.tabela_simbolos[var_name] = ("char", self.char_width, self.offset)
                self.offset += self.char_width
                if (len(self.token_buffer) > 3): #Declaração com atribuição de valor
                    char_value = self.token_buffer[3][1][0] #Primeira letra da string, já que o Python não diferencia string de char
                    self.__gerar_codigo_intermediario__(var_name, char_value, "ATRIB")
            elif (pattern == "DECL INT"):
                var_name = self.token_buffer[1][1]
                if (var_name in self.tabela_simbolos.keys()):
                    print("\n")
                    print("Erro: Variável já declarada")
                    print("Variável:")
                    print(var_name)
                    self.error_flag = True
                    return False
                self.tabela_simbolos[var_name] = ("int", self.int_width, self.offset)
                self.offset += self.int_width
                if (len(self.token_buffer) > 3): #Declaração com atribuição de valor
                    int_value = self.token_buffer[3][1]
                    self.__gerar_codigo_intermediario__(var_name, int_value, "ATRIB")
            elif (pattern == "DECL FLOAT"):
                var_name = self.token_buffer[1][1]
                if (var_name in self.tabela_simbolos.keys()):
                    print("\n")
                    print("Erro: Variável já declarada")
                    print("Variável:")
                    print(var_name)
                    self.error_flag = True
                    return False
                self.tabela_simbolos[var_name] = ("float", self.float_width, self.offset)
                self.offset += self.float_width
                if (len(self.token_buffer) > 3): #Declaração com atribuição de valor
                    float_value = self.token_buffer[3][1]
                    self.__gerar_codigo_intermediario__(var_name, float_value, "ATRIB")

            #Atribuições
            if (pattern == "ATRIB STRING"):
                var_name = self.token_buffer[0][1]
                if (var_name in self.tabela_simbolos.keys()):
                    if (self.tabela_simbolos[var_name][0] == "char"):
                        char_value = self.token_buffer[2][1][0] #Primeira letra da string, já que o Python não diferencia string de char
                    elif (self.tabela_simbolos[var_name][0] == "int"): #Alargamento para int
                        int_value = ord(self.token_buffer[2][1][0])
                    elif (self.tabela_simbolos[var_name][0] == "float"): #Alargamento para float
                        float_value = float(ord(self.token_buffer[2][1][0]))
                else:
                    print("\n")
                    print("Variável não declarada:")
                    print(var_name)
                    self.error_flag = True
                    return False
            elif (pattern == "ATRIB INT"):
                var_name = self.token_buffer[0][1]
                if (var_name in self.tabela_simbolos.keys()):
                    if (self.tabela_simbolos[var_name][0] == "int"):
                        int_value = self.token_buffer[2][1]
                        self.__gerar_codigo_intermediario__(var_name, int_value, "ATRIB")
                    elif (self.tabela_simbolos[var_name][0] == "float"): #Alargamento para float
                        float_value = float(self.token_buffer[2][1])
                        self.__gerar_codigo_intermediario__(var_name, float_value, "ATRIB")
                    elif (self.tabela_simbolos[var_name][0] == "char"): #Atribuição de char (pode ser permitido ou não)
                        char_value = self.token_buffer[2][1]
                        if ((char_value > 0) and (char_value <= 255)):
                            char_value = chr(char_value)
                            self.__gerar_codigo_intermediario__(var_name, char_value, "ATRIB")
                        else:
                            print("\n")
                            print("Erro de tipo")
                            print("Variável:")
                            print(var_name)
                            print("Tipo:")
                            print(self.tabela_simbolos[var_name][0])
                            print("Valor atribuído:")
                            print(self.token_buffer[2][1])
                            self.error_flag = True
                            return False
                else:
                    print("\n")
                    print("Variável não declarada:")
                    print(var_name)
                    self.error_flag = True
                    return False
            elif (pattern == "ATRIB FLOAT"):
                var_name = self.token_buffer[0][1]
                if (var_name in self.tabela_simbolos.keys()):
                    if (self.tabela_simbolos[var_name][0] == "float"):
                        float_value = self.token_buffer[2][1]
                        self.__gerar_codigo_intermediario__(var_name, float_value, "ATRIB")
                    else: #Atribuição ilegal
                        print("\n")
                        print("Erro de tipo")
                        print("Variável:")
                        print(var_name)
                        print("Tipo:")
                        print(self.tabela_simbolos[var_name][0])
                        print("Valor atribuído:")
                        print(self.token_buffer[2][1])
                        self.error_flag = True
                        return False
                else:
                    print("Variável não declarada:")
                    print(var_name)
                    self.error_flag = True
                    return False
            elif (pattern == "ATRIB"):
                var_name = self.token_buffer[0][1]
                second_var_name = self.token_buffer[2][1]
                if ((var_name in self.tabela_simbolos.keys()) and (second_var_name in self.tabela_simbolos.keys())):
                    tipo_var1 = self.tabela_simbolos[var_name][0]
                    tipo_var2 = self.tabela_simbolos[second_var_name][0]

                    #Verificar compatibilidade de tipos
                    if (tipo_var1 == tipo_var2):
                        return True
                    else:
                        if (self.type_priority.index(tipo_var1) <= self.type_priority.index(tipo_var2)):
                            self.__gerar_codigo_intermediario__(var_name, second_var_name, "ATRIB", True)
                        else:
                            print("\n")
                            print("Erro de Tipo")
                            print("Variável 1:")
                            print(var_name, tipo_var1)
                            print("Variável 2:")
                            print(second_var_name, tipo_var2)
                            self.error_flag = True
                            return False


            #if (pattern == "BLOCK_END"):
                #self.current_tree_node = self.block_node_father
                #self.buffer = []
                #return True
                #self.left_flag = False
                #self.buffer = []
                #return True
            #self.old_node = self.current_tree_node
            #self.new_node = self.current_tree_node.addChild(pattern)

            #if (self.current_tree_node.left == None):
                #self.current_tree_node.setLeft(pattern)
                #self.current_tree_node.left.father = self.current_tree_node
                #self.old_node = self.current_tree_node
                #self.current_tree_node = self.current_tree_node.left
            #elif (self.current_tree_node.right == None):
                #self.current_tree_node.setRight(pattern)
                #self.current_tree_node.right.father = self.current_tree_node
                #self.old_node = self.current_tree_node
                #self.current_tree_node = self.current_tree_node.right

            #if (pattern == "CLASS") or (pattern == "FUNC"):
                #self.block_node_father = self.current_tree_node
                #self.current_tree_node = self.new_node
        else:
            if (self.buffer[0] == "if"):
                analise_condicional = self.__analisar_condicional__(self.buffer, self.token_buffer)
                if (analise_condicional == False):
                    self.error_flag = True
                    return False
            elif (self.buffer[0] == "else"):
                new_label = "L"
                new_label += str(self.goto_count)
                self.goto_count += 1
                self.__gerar_codigo_intermediario__("goto", new_label, "GOTO")
                self.__gerar_codigo_intermediario__("goto", self.goto_labels[-1], "LABEL")
                self.goto_labels.append(new_label)
            else:
                for item in self.buffer:
                    if item in "+-*/":
                        item_index = self.buffer.index(item)
                        #temp = self.buffer[:item_index]
                        #temp2 = self.buffer[item_index:]
                        #token_backup = self.token_buffer
                        analise_aritmetica = self.__analisar_aritmetica__(self.buffer, self.token_buffer)
                        if (analise_aritmetica == False):
                            self.error_flag = True
                            return False
                        #self.analisar_expr_aritmetica(temp, temp2)#, token_backup)
                        break

        self.buffer = []
        self.token_buffer = []

    def __parse_tokens__(self):
        self.token_pointer = 0
        while (self.token_pointer < len(self.tokens)):
            #print(self.token_pointer)
            self.token_buffer.append(self.tokens[self.token_pointer])
            current_token = self.tokens[self.token_pointer][0]
            if (current_token == "KEYWORD") or (current_token == "OPERATOR"):
                current_token = self.tokens[self.token_pointer][1] #Utilizar o valor no caso das palavras-chave e operadores
            self.buffer.append(current_token)
            #print(current_token)

            self.token_pointer += 1
            if (current_token == "SEMICOLON") or (current_token == "LBRACE") or (current_token == "RBRACE"):
                #print("Analisando buffer")
                analise_semantica = self.__analisar_buffer__()
                if (analise_semantica == False):
                    self.error_flag = True
                    return False

        #Garantia de que o programa irá retornar False em caso de erros
        #Isso serve para evitar que alguma recursão faça o programa retornar True mesmo com erros
        if (self.error_flag):
            return False

        if (len(self.goto_labels) > 0):
            self.__gerar_codigo_intermediario__("goto", self.goto_labels[-1], "LABEL")        

        #self.tree.printTree()
        print("Código analisado com sucesso")
        print("Tabela de símbolos atualizada:")
        print(self.tabela_simbolos)
        print("Código intermediário gerado:")
        print(self.codigo_gerado)
        print("\n")

        return True
            
            

    def parse_file(self, arquivo: str, buffer_size: int):
        self.analisador_sintatico = AnalisadorSintatico()
        analise_sintatica = self.analisador_sintatico.parse_file(arquivo, buffer_size)
        if (analise_sintatica):
            self.tokens = self.analisador_sintatico.tokens
            #print(self.tokens)
            print("Analisando arquivo", arquivo)
            resultado_analise = self.__parse_tokens__()
            if (resultado_analise == True):
                if (self.export_to_file == True):
                    nome_arquivo = arquivo
                    nome_arquivo = nome_arquivo.replace(".java", "_codigo_intermediario.txt")
                    print("Exportando código intermediário para", nome_arquivo)
                    novo_arquivo = open(nome_arquivo, "w")
                    for item in self.codigo_gerado:
                        novo_arquivo.write(item)
                        novo_arquivo.write("\n")
                    novo_arquivo.close()
            print("\n")

#Testes
#analisador = AnalisadorSemantico()
#analisador.parse_file("teste.java", 10)
#analisador.parse_file("erro_escopo.java", 10)
#analisador.parse_file("erro_tipos.java", 10)
AnalisadorSemantico().parse_file("teste.java", 10)
AnalisadorSemantico().parse_file("erro_escopo.java", 10)
AnalisadorSemantico().parse_file("erro_tipos.java", 10)