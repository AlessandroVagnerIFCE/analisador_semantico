#Analisador sintático com tabela preditiva
#Autor: Alessandro Vagner Lyra Rodrigues
#Feito como trabalho da disciplina de Compiladores
#Data: 01/11/2026
#Testado com Python versão 3.12.3

#Lê um código em Java utilizando o analisador léxico do trabalho anterior
#Indica se houver algum erro sintático

#OBS: A gramática utilizada para definir a tabela preditiva é simplificada, portanto não funciona com todo código exatamente
#Utilize o arquivo teste.java para um cenário em que não há erros
#Utilize os arquivos erro_pilha.java e erro_tabela.java para cenários com erros sintáticos

from analisador_lexico import AnalizadorLexico
from stackLL import Stack


class AnalisadorSintatico:
    def __init__(self):
        self.stack = Stack()
        self.gramatica = {("PROG", "public"):["public", "class", "ID", "LBRACE", "public", "static", "void", "ID", "LPAREN", "RPAREN", "LBRACE", "CMDS", "RBRACE", "RBRACE"],
                          ("CMDS", "RBRACE"):["$"], #Sem instruções
                          ("CMDS", "int"):["CMD", "CMDS"], #Declarações
                          ("CMDS", "float"):["CMD", "CMDS"],
                          ("CMDS", "char"):["CMD", "CMDS"],
                          ("CMD", "int"):["int", "ID", "SEMICOLON"],
                          ("CMD", "float"):["float", "ID", "SEMICOLON"],
                          ("CMD", "char"):["char", "ID", "SEMICOLON"],
                          ("CMDS", "ID"):["CMD", "CMDS"], #Atribuições
                          ("CMD", "ID"):["ID", "=", "E", "SEMICOLON"],
                          ("CMDS", "if"):["CMD", "CMDS"],
                          ("CMD", "if"):["if", "LPAREN", "COND", "RPAREN", "LBRACE", "CMDS", "RBRACE", "ELSE"], #Condicionais
                          ("COND", "NUM_INT"):["E", "OP_REL", "E"],
                          ("COND", "NUM_FLOAT"):["E", "OP_REL", "E"],
                          ("COND", "ID"):["E", "OP_REL", "E"],
                          ("OP_REL", "=="):["=="],
                          ("OP_REL", "!="):["!="],
                          ("OP_REL", ">="):[">="],
                          ("OP_REL", "<="):["<="],
                          ("OP_REL", ">"):[">"],
                          ("OP_REL", "<"):["<"],
                          ("ELSE", "else"):["else", "LBRACE", "CMDS", "RBRACE", "CMDS"],
                          ("ELSE", "int"):["$"],
                          ("ELSE", "float"):["$"],
                          ("ELSE", "char"):["$"],
                          ("ELSE", "ID"):["$"],
                          ("ELSE", "if"):["$"],
                          ("E", "NUM_INT"):["NUM_INT", "E'"], #Aritmética
                          ("E", "NUM_FLOAT"):["NUM_FLOAT", "E'"],
                          ("E", "ID"):["ID", "E'"],
                          ("E", "LPAREN"):["LPAREN", "E", "RPAREN", "E'"],
                          ("E'", "SEMICOLON"):["$"],
                          ("E'", "RPAREN"):["$"],
                          ("E'", "+"):["+", "E"],
                          ("E'", "-"):["-", "E"],
                          ("E'", "*"):["*", "E"],
                          ("E'", "/"):["/", "E"],
                          ("E'", "=="):["$"],
                          ("E'", "!="):["$"],
                          ("E'", ">="):["$"],
                          ("E'", "<="):["$"],
                          ("E'", ">"):["$"],
                          ("E'", "<"):["$"],
                          }

    def __analisar_sintaxe__(self):
        self.token_pointer = 0
        self.stack.push("PROG")
        while (self.token_pointer < len(self.tokens)):
            current_stack = self.stack.peek()
            current_token = self.tokens[self.token_pointer][0]

            if (current_token == "KEYWORD") or (current_token == "OPERATOR"):
                current_token = self.tokens[self.token_pointer][1] #Utilizar o valor no caso das palavras-chave e operadores

            #Somente para demonstração
            #print("Valores atuais da pilha e do ponteiro:")
            #print(current_stack)
            #print(current_token)

            #Match entre oque está no topo da pilha e o que está no ponteiro de tokens
            if (current_token == current_stack):
                self.token_pointer += 1
                self.stack.pop()
                #print("Match entre a pilha e o ponteiro, removendo item da pilha e movendo o ponteiro")
                continue

            if (current_stack == "$"):
                self.stack.pop()
                #print("Valor nulo na pilha")
                continue

            stack_token = (current_stack, current_token)
            if (stack_token) in self.gramatica.keys():
                #print("Existe produção válida na gramática, atualizando a pilha")
                self.stack.pop()
                deriv = self.gramatica[stack_token][::-1] #Inverter a ordem para adicionar na pilha
                for item in deriv:
                    self.stack.push(item)
                    #print("Item adicionado à pilha:") #Somente para mostrar o que está sendo adicionado na pilha
                    #print(item)
            else:
                print("\n")
                print("Valor inesperado encontrado")
                print("Valor esperado:")
                print(current_stack)
                print("Valor encontrado:")
                print(current_token)

                if (current_stack == "E"):
                    print("Falta um operando na expressão")
                elif (current_stack == "RPAREN"):
                    print("Parêntese não fechado")
                elif (current_stack == "RBRACKET"):
                    print("Colchete não fechado")
                elif (current_stack == "RBRACE"):
                    print("Chave não fechada")
                elif (current_stack == "SEMICOLON"):
                    print("Ausência de ponto-e-vírgula no fim de uma expressão")
                return False
            #print("\n")
        return True

    def parse_file(self, arquivo: str, buffer_size: int):
        self.analisador_lexico = AnalizadorLexico(arquivo, buffer_size)
        self.tokens = self.analisador_lexico.obter_tokens()
        return self.__analisar_sintaxe__()


#Testes
#AnalisadorSintatico().parse_file("teste.java", 10)