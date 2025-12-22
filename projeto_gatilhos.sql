CREATE DATABASE db_trabalho3B;
USE db_trabalho3B;

CREATE TABLE Autores (
    ID_autor INT AUTO_INCREMENT PRIMARY KEY,
    Nome_autor VARCHAR(255) NOT NULL,
    Nacionalidade VARCHAR(255),
    Data_nascimento DATE,
    Biografia TEXT
);

CREATE TABLE Generos (
    ID_genero INT AUTO_INCREMENT PRIMARY KEY,
    Nome_genero VARCHAR(255) NOT NULL
);

CREATE TABLE Editoras (
    ID_editora INT AUTO_INCREMENT PRIMARY KEY,
    Nome_editora VARCHAR(255) NOT NULL,
    Endereco_editora TEXT
);

CREATE TABLE Livros (
    ID_livro INT AUTO_INCREMENT PRIMARY KEY,
    Titulo VARCHAR(255) NOT NULL,
    Autor_id INT,
    ISBN VARCHAR(13) NOT NULL,
    Ano_publicacao INT,
    Genero_id INT,
    Editora_id INT,
    Quantidade_disponivel INT,
    Resumo TEXT,
    FOREIGN KEY (Autor_id) REFERENCES Autores(ID_autor),
    FOREIGN KEY (Genero_id) REFERENCES Generos(ID_genero),
    FOREIGN KEY (Editora_id) REFERENCES Editoras(ID_editora)
);

CREATE TABLE Usuarios (
    ID_usuario INT AUTO_INCREMENT PRIMARY KEY,
    Nome_usuario VARCHAR(255) NOT NULL,
    Email VARCHAR(255),
    Numero_telefone VARCHAR(15),
    Data_inscricao DATE,
    Multa_atual DECIMAL(10, 2)
);

CREATE TABLE Emprestimos (
    ID_emprestimo INT AUTO_INCREMENT PRIMARY KEY,
    Usuario_id INT,
    Livro_id INT,
    Data_emprestimo DATE,
    Data_devolucao_prevista DATE,
    Data_devolucao_real DATE,
    Status_emprestimo ENUM('pendente', 'devolvido', 'atrasado'),
    FOREIGN KEY (Usuario_id) REFERENCES Usuarios(ID_usuario),
    FOREIGN KEY (Livro_id) REFERENCES Livros(ID_livro)
);

CREATE TABLE Auditoria_Logs (
    ID_log INT AUTO_INCREMENT PRIMARY KEY,
    Tabela_afetada VARCHAR(50),
    Acao VARCHAR(20),
    Usuario_sistema VARCHAR(50),
    Detalhes TEXT,
    Data_hora DATETIME DEFAULT CURRENT_TIMESTAMP
);

DELIMITER //
-- Impedir empréstimo se não houver estoque
CREATE TRIGGER val_estoque_livro
BEFORE INSERT ON Emprestimos
FOR EACH ROW
BEGIN
    DECLARE qtd INT;
    SELECT Quantidade_disponivel INTO qtd FROM Livros WHERE ID_livro = NEW.Livro_id;
    IF qtd <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Erro: Livro sem estoque disponível para empréstimo.';
    END IF;
END //

-- ==========================================
-- GATILHOS (TRIGGERS)
-- ==========================================
delimiter //

-- -----------------------------------------------------
-- GRUPO 1: VALIDAÇÃO
-- -----------------------------------------------------

-- 1. verificar se há estoque antes de emprestar
create trigger trg_valida_estoque
before insert on Emprestimos
for each row
begin
    declare qtd int;
    select Quantidade_disponivel into qtd from Livros where ID_livro = new.Livro_id;
    if qtd <= 0 then
        signal sqlstate '45000' set message_text = 'Erro: Livro sem estoque disponível.';
    end if;
end //

-- 2. impedir empréstimo se o usuário tiver multa alta (> 50)
create trigger trg_valida_multa
before insert on Emprestimos
for each row
begin
    declare v_multa decimal(10,2);
    select Multa_atual into v_multa from Usuarios where ID_usuario = new.Usuario_id;
    if v_multa > 50.00 then
        signal sqlstate '45000' set message_text = 'Erro: Usuário possui multas pendentes acima de R$ 50,00.';
    end if;
end //

-- 3. data de devolução não pode ser menor que data de empréstimo
create trigger trg_valida_datas
before insert on Emprestimos
for each row
begin
    if new.Data_devolucao_prevista < new.Data_emprestimo then
        signal sqlstate '45000' set message_text = 'Erro: Data de devolução inválida (anterior ao empréstimo).';
    end if;
end //

-- 4. impedir que o estoque fique negativo manualmente
create trigger trg_valida_estoque_negativo
before update on Livros
for each row
begin
    if new.Quantidade_disponivel < 0 then
        signal sqlstate '45000' set message_text = 'Erro: Estoque não pode ser negativo.';
    end if;
end //

-- 5. impedir exclusão de livro que possui empréstimos pendentes
create trigger trg_valida_delete_livro
before delete on Livros
for each row
begin
    declare qtd_pendente int;
    select count(*) into qtd_pendente from Emprestimos 
    where Livro_id = old.ID_livro and Status_emprestimo = 'pendente';
    
    if qtd_pendente > 0 then
        signal sqlstate '45000' set message_text = 'Erro: Livro emprestado não pode ser excluído.';
    end if;
end //


-- -----------------------------------------------------
-- GRUPO 2: GERAÇÃO AUTOMÁTICA DE VALORES
-- -----------------------------------------------------

-- 6. preencher data de inscrição com hoje se vier nula
create trigger trg_gera_data_inscricao
before insert on Usuarios
for each row
begin
    if new.Data_inscricao is null then
        set new.Data_inscricao = curdate();
    end if;
end //

-- 7. definir multa como 0.00 se vier nula
create trigger trg_gera_multa_padrao
before insert on Usuarios
for each row
begin
    if new.Multa_atual is null then
        set new.Multa_atual = 0.00;
    end if;
end //

-- 8. colocar nome do usuário em maiúsculo (padronização)
create trigger trg_formata_nome_usuario
before insert on Usuarios
for each row
begin
    set new.Nome_usuario = upper(new.Nome_usuario);
end //

-- 9. status padrão 'pendente' se não informado
create trigger trg_gera_status_padrao
before insert on Emprestimos
for each row
begin
    if new.Status_emprestimo is null or new.Status_emprestimo = '' then
        set new.Status_emprestimo = 'pendente';
    end if;
end //

-- 10. data prevista automática (7 dias) se não informada
create trigger trg_gera_data_prevista
before insert on Emprestimos
for each row
begin
    if new.Data_devolucao_prevista is null then
        set new.Data_devolucao_prevista = date_add(new.Data_emprestimo, interval 7 day);
    end if;
end //


-- -----------------------------------------------------
-- GRUPO 3: ATUALIZAÇÃO AUTOMÁTICA (PÓS-EVENTO)
-- -----------------------------------------------------

-- 11. baixar estoque ao inserir empréstimo
create trigger trg_atualiza_estoque_emprestimo
after insert on Emprestimos
for each row
begin
    update Livros set Quantidade_disponivel = Quantidade_disponivel - 1
    where ID_livro = new.Livro_id;
end //

-- 12. repor estoque ao devolver livro
create trigger trg_atualiza_estoque_devolucao
after update on Emprestimos
for each row
begin
    if new.Status_emprestimo = 'devolvido' and old.Status_emprestimo != 'devolvido' then
        update Livros set Quantidade_disponivel = Quantidade_disponivel + 1
        where ID_livro = new.Livro_id;
    end if;
end //

-- 13. repor estoque se um empréstimo for excluído
create trigger trg_atualiza_estoque_cancelamento
after delete on Emprestimos
for each row
begin
    if old.Status_emprestimo != 'devolvido' then
        update Livros set Quantidade_disponivel = Quantidade_disponivel + 1
        where ID_livro = old.Livro_id;
    end if;
end //

-- 14. calcular multa automaticamente em caso de atraso
create trigger trg_calcula_multa_atraso
after update on Emprestimos
for each row
begin
    declare dias int;
    if new.Status_emprestimo = 'devolvido' and new.Data_devolucao_real > new.Data_devolucao_prevista then
        set dias = datediff(new.Data_devolucao_real, new.Data_devolucao_prevista);
        update Usuarios set Multa_atual = Multa_atual + (dias * 2.00)
        where ID_usuario = new.Usuario_id;
    end if;
end //

-- 15. sincronizar status para 'devolvido' se data real for preenchida
create trigger trg_sincroniza_status
before update on Emprestimos
for each row
begin
    if new.Data_devolucao_real is not null and old.Data_devolucao_real is null then
        set new.Status_emprestimo = 'devolvido';
    end if;
end //


-- -----------------------------------------------------
-- GRUPO 4: AUDITORIA (LOGS)
-- -----------------------------------------------------

-- 16. log de novos usuários
create trigger trg_log_novo_usuario
after insert on Usuarios
for each row
begin
    insert into Auditoria_Logs (Tabela_afetada, Acao, Detalhes)
    values ('Usuarios', 'INSERT', concat('Novo usuário: ', new.Nome_usuario));
end //

-- 17. log de alteração em livros
create trigger trg_log_alteracao_livro
after update on Livros
for each row
begin
    insert into Auditoria_Logs (Tabela_afetada, Acao, Detalhes)
    values ('Livros', 'UPDATE', concat('Livro ID ', new.ID_livro, ' Qtd: ', old.Quantidade_disponivel, '->', new.Quantidade_disponivel));
end //

-- 18. log de mudança de status de empréstimo
create trigger trg_log_alteracao_status
after update on Emprestimos
for each row
begin
    if old.Status_emprestimo != new.Status_emprestimo then
        insert into Auditoria_Logs (Tabela_afetada, Acao, Detalhes)
        values ('Emprestimos', 'UPDATE', concat('ID ', new.ID_emprestimo, ': ', old.Status_emprestimo, ' -> ', new.Status_emprestimo));
    end if;
end //

-- 19. log de exclusão de livros
create trigger trg_log_exclusao_livro
after delete on Livros
for each row
begin
    insert into Auditoria_Logs (Tabela_afetada, Acao, Detalhes)
    values ('Livros', 'DELETE', concat('Excluído: ', old.Titulo));
end //

-- 20. log de alteração de multa
create trigger trg_log_alteracao_multa
after update on Usuarios
for each row
begin
    if old.Multa_atual != new.Multa_atual then
        insert into Auditoria_Logs (Tabela_afetada, Acao, Detalhes)
        values ('Usuarios', 'UPDATE', concat('Multa User ', new.ID_usuario, ': ', old.Multa_atual, ' -> ', new.Multa_atual));
    end if;
end //

delimiter ;