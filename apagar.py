# 📁 apagar.py



class Registro:
    def __init__(_,nome,idade,montante):
        _.nome = nome
        _.idade = idade
        _.montante = montante
    
    @property
    def mostrar(_):
        print(f"O usuario: {_.nome} tem {_.idade} anos de vida com R$: {_.montante} reais na conta")
        
        

Usuario = Registro('Henriq',42,20.00)

Usuario.mostrar
        
        
       
        
